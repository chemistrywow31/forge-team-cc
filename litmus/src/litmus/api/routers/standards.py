"""Standards router — standard-overview guard-checks page (M5-T05, §8.4, R21, R22).

Public route
------------
GET /standards/{version_id}/overview
    HTML (default): renders the guard-checks list + static lifecycle legend.
    JSON (?format=json): returns the same guard payload the CLI refusal path
    prints — same-source API (R21, no second state semantics).

The module-level ``_VERSION_STORE`` holds version data dicts keyed by id.
``register_version(version)`` populates it (called by the DB layer once
connected).  When a version is absent from the store, ``_make_stub_version``
returns a development-mode stub so the page renders without a live DB
(M5-T05 scope; real DB integration follows in a later milestone).

Requirements: §8.4 (guard-checks list, lifecycle diagram as static legend);
              R21 (CLI+Web same-source API); R22 (read-only page).
Source: spec-delta.md §R21 §R22; plan m5c-overview-audit.md M5-T05.
Milestone: M5.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse, Response
from jinja2 import Environment, FileSystemLoader, select_autoescape

from litmus.api.services.guard_checks import compute_guard_checks

# ---------------------------------------------------------------------------
# Jinja2 environment — shared templates directory
# ---------------------------------------------------------------------------

_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "web" / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)

# ---------------------------------------------------------------------------
# Module-level version store (populated by DB layer; stub fallback for dev)
# ---------------------------------------------------------------------------

_VERSION_STORE: dict[str, dict[str, Any]] = {}

# Development/test stub — kappa below threshold to exercise disagreement-queue
# deep-link path (§8.5).  Replaced by real data once DB layer is wired.
_STUB_VERSION: dict[str, Any] = {
    "kappa": 0.72,
    "kappa_threshold": 0.8,
    "kappa_source_link": "/label/disagreement",
    "kappa_next_actor": "annotation-lead",
    "judge_precision": 0.85,
    "judge_recall": 0.82,
    "judge_pr_threshold": 0.8,
    "judge_source_link": "/judge/calibration",
    "judge_next_actor": None,
    "sample_n": 120,
    "sample_n_threshold": 246,
    "sample_source_link": "/sampling/plan",
    "sample_next_actor": "sampling-lead",
}


def register_version(version: dict[str, Any]) -> None:
    """Register a StandardVersion dict in the module-level store.

    Called by the DB layer once a version is fetched/persisted.  The ``id``
    key must be present and will be coerced to ``str`` for the store key.

    Args:
        version: Version data dict including at minimum an ``"id"`` key.
    """
    _VERSION_STORE[str(version["id"])] = version


def _make_stub_version(version_id: str) -> dict[str, Any]:
    """Return a dev-mode stub version when the DB layer is not yet wired.

    Args:
        version_id: UUID string of the requested version.

    Returns:
        Stub version dict with development-mode guard values.
    """
    return {**_STUB_VERSION, "id": version_id}


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(tags=["standards"])


@router.get("/standards/{version_id}/overview")
def get_standard_overview(
    version_id: str,
    format: str = "html",
) -> Response:
    """GET /standards/{id}/overview — guard-checks list (§8.4, R21, R22).

    Returns the guard-checks payload as HTML (default) or JSON
    (?format=json).  Both surfaces consume the same ``compute_guard_checks``
    result — no second state semantics (R21).

    The lifecycle diagram is rendered as a static aria-hidden legend only,
    never as the primary status source (§8.4).  The page is read-only;
    no write controls are present (R22).

    Args:
        version_id: UUID of the StandardVersion to render.
        format: Response format — "html" (default) or "json".

    Returns:
        HTMLResponse or JSONResponse carrying the guard-checks payload.
    """
    version = _VERSION_STORE.get(version_id)
    if version is None:
        version = _make_stub_version(version_id)

    guards = compute_guard_checks(version)

    if format == "json":
        return JSONResponse({"guards": guards, "version_id": version_id})

    tmpl = _JINJA_ENV.get_template("standard_overview.html")
    html_content = tmpl.render(version_id=version_id, guards=guards)
    return HTMLResponse(html_content)
