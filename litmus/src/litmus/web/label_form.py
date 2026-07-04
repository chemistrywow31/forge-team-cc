"""SSR label form router — SME capability-verified label form (R24, M3-T07, M3-T08).

Routes:
  GET    /label/{token}         Verify HMAC capability; render blind SME label form.
  GET    /label/{token}/kappa   Batch-boundary κ stub (null during active labeling).
  PATCH  /label/{token}         Save/overwrite draft label (pre-submit edit, R24).
  POST   /label/{token}/submit  Final submit; annotation becomes append-only (R24).

Append-only guarantee (spec §8.5 — 送出後 append-only; 更正走新一輪):
  A submitted annotation is immutable at the app layer.  A PATCH after submit
  returns 409 Conflict.  Corrections require opening a new round.

Draft state is stored in request.app.state (per-app-instance) so that:
  1. Session resume via the same signed link restores draft progress (TC-M3-16).
  2. Test isolation is guaranteed: each TestClient wraps a distinct app instance
     with its own State object, so no cross-test contamination occurs.

Source: spec-delta.md §R24; design.md §"Affected components" (web/ label form);
m3-labelform-core.md §M3-T07 §M3-T08; TC-M3-15, TC-M3-16.
Milestone: M3-T08.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

from litmus.api.schemas.label import AnnotatorView, ItemLabelView, LabelDraftRequest
from litmus.golden.assignment import GoldenSetAnnotations
from litmus.golden.assignment import annotator_view as build_view
from litmus.web.capability import verify

router = APIRouter()

# Jinja2 environment — shared across requests; templates live beside this module.
_TEMPLATES_DIR: Path = Path(__file__).parent / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)

_SCOPE_MIN_PARTS = 3  # "task:{golden_set_id}:{annotator_id}"


def _get_drafts(request: Request) -> dict[tuple[str, str], dict[str, Any]]:
    """Return the per-app-instance draft store from request.app.state.

    Keyed by (scope, item_id).  Isolated per FastAPI app instance so each
    TestClient in the test suite starts with an empty store (TC-M3-16 isolation).
    """
    if not hasattr(request.app.state, "label_drafts"):
        request.app.state.label_drafts = {}
    drafts: dict[tuple[str, str], dict[str, Any]] = request.app.state.label_drafts
    return drafts


def _render_form(view: AnnotatorView, scope: str, token: str = "") -> str:
    """Render label_form.html with the given annotator view, scope, and token."""
    tmpl = _JINJA_ENV.get_template("label_form.html")
    return tmpl.render(view=view, scope=scope, token=token)


# ---------------------------------------------------------------------------
# Routes — more-specific paths (extra segment /kappa, /submit) first so
# FastAPI does not need to disambiguate at runtime.
# ---------------------------------------------------------------------------


@router.get("/label/{token}/kappa")
def get_label_kappa(token: str) -> dict[str, str | None]:
    """GET /label/{token}/kappa — batch-boundary κ stub (R8, R24).

    κ is only computed at a closed batch boundary (spec §8.5).  During active
    labeling this endpoint returns kappa=null with an explanatory reason so
    clients know the batch is still open and no spurious value is exposed.
    """
    verify(token)
    return {
        "kappa": None,
        "reason": ("κ is batch-boundary-only; not computed during active labeling (R8, spec §8.5)"),
    }


@router.patch("/label/{token}", status_code=200)
def patch_label_draft(
    token: str,
    body: LabelDraftRequest,
    request: Request,
) -> dict[str, str]:
    """PATCH /label/{token} — save or overwrite a draft label (pre-submit, R24).

    Spec §8.5 — 送出前上一題可改: a draft may be saved and overwritten any number
    of times before the final POST /submit.  After submit the annotation is
    append-only and this route returns 409 Conflict.
    """
    scope = verify(token)
    drafts = _get_drafts(request)
    key: tuple[str, str] = (scope, body.item_id)
    existing = drafts.get(key)
    if existing is not None and existing.get("submitted", False):
        raise HTTPException(
            status_code=409,
            detail={
                "error": "append_only",
                "reason": (
                    "Annotation already submitted; corrections require a new round (R24 §8.5)"
                ),
            },
        )
    drafts[key] = {
        "verdict": body.verdict,
        "reason": body.reason,
        "submitted": False,
    }
    return {"status": "ok", "item_id": body.item_id}


@router.post("/label/{token}/submit", status_code=200)
def submit_label(
    token: str,
    body: LabelDraftRequest,
    request: Request,
) -> dict[str, str]:
    """POST /label/{token}/submit — final label submit; append-only thereafter (R24).

    Spec §8.5 — 送出後 append-only; 更正走新一輪: once submitted the annotation is
    immutable at the app layer.  Subsequent PATCH requests on the same item are
    rejected with 409 Conflict.
    """
    scope = verify(token)
    drafts = _get_drafts(request)
    key: tuple[str, str] = (scope, body.item_id)
    drafts[key] = {
        "verdict": body.verdict,
        "reason": body.reason,
        "submitted": True,
    }
    return {"status": "submitted", "item_id": body.item_id}


@router.get("/label/{token}", response_class=HTMLResponse)
def get_label_form(token: str, request: Request) -> HTMLResponse:
    """GET /label/{token} — verify signed capability; render blind SME label form (R24).

    Also loads saved draft state so that re-opening the same signed link restores
    partial labeling progress (spec §8.5 interrupted-session resume via same link).
    No co-annotator state is included in the view (R8 blind boundary).
    """
    scope = verify(token)

    # Scope format: "task:{golden_set_id}:{annotator_id}"
    parts = scope.split(":")
    if len(parts) >= _SCOPE_MIN_PARTS:
        golden_set_id = parts[1]
        annotator_id = parts[-1]
    else:
        golden_set_id = ""
        annotator_id = scope

    # Load saved draft items for session resume.
    drafts = _get_drafts(request)
    draft_items = [
        ItemLabelView(item_id=item_id, labels={"verdict": entry["verdict"]})
        for (s, item_id), entry in drafts.items()
        if s == scope
    ]

    if draft_items:
        view = AnnotatorView(annotator_id=annotator_id, items=draft_items)
    else:
        # No saved drafts — build empty blind view (M3-T07 behaviour).
        data = GoldenSetAnnotations(set_id=golden_set_id)
        view = build_view(data, annotator_id)

    html = _render_form(view, scope, token)
    return HTMLResponse(content=html)
