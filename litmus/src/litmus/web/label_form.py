"""SSR label form router — SME capability-verified label form (R24, M3-T07).

Route:
  GET /label/{token}   Verify HMAC capability; render blind SME label form (R24).

The form is rendered via Jinja2 templates (BC3 SSR+htmx).  The annotator view is
structurally blind (AnnotatorView from golden/assignment.py): no co-annotator field
exists in the schema, so it cannot be accidentally populated or forwarded.

Source: spec-delta.md §R24; design.md §"Affected components" (web/ label form);
m3-labelform-core.md §M3-T07; TC-M3-15.
Milestone: M3-T07.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

from litmus.api.schemas.label import AnnotatorView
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


def _render_form(view: AnnotatorView, scope: str) -> str:
    """Render label_form.html with the given annotator view and scope."""
    tmpl = _JINJA_ENV.get_template("label_form.html")
    return tmpl.render(view=view, scope=scope)


@router.get("/label/{token}", response_class=HTMLResponse)
def get_label_form(token: str) -> HTMLResponse:
    """GET /label/{token} — verify signed capability; render blind SME label form (R24).

    Steps:
      1. Verify HMAC token → scope (raises HTTP 403 on tamper/expiry).
      2. Parse scope to extract ``golden_set_id`` and ``annotator_id``.
      3. Build a structurally-blind AnnotatorView (empty items until M3-T08 writes).
      4. Render label_form.html — no co-annotator field anywhere in the template.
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

    # Build blind view — empty items for M3-T07; DB-backed items added in M3-T08.
    data = GoldenSetAnnotations(set_id=golden_set_id)
    view = build_view(data, annotator_id)

    html = _render_form(view, scope)
    return HTMLResponse(content=html)
