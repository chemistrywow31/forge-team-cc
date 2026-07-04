"""Replay API router (M5-T03, R17, R21).

Routes
------
POST /replay
    Trigger a 30-day impact replay for a StandardVersion (R17, §5.3).
    CLI: `litmus replay --window 30d`.  Same payload as Web (R21).
GET  /replay/{version_id}
    Retrieve the latest replay report for a version.  Read-only (R22).

Requirements: R17 (replay before publish), R21 (CLI+Web same payload), R22 (read-only).
Source: spec-delta.md §R17 §R21; design.md §"CLI command map"; plan m5b-replay.md M5-T03.
Milestone: M5.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["replay"])


@router.post("/replay")
def create_replay(version_id: str, window_days: int = 30) -> dict[str, str]:
    """POST /replay — trigger an N-day replay run for a StandardVersion (R17, R21).

    In production: validates the version is in approved_direction, dispatches
    run_replay, persists the ReplayReport, returns the report id.
    Full DB wiring follows M5-T04 render pass.

    Args:
        version_id:  UUID string of the StandardVersion to replay.
        window_days: Look-back window in days (default 30).

    Returns:
        Accepted payload: {version_id, window_days, status="accepted"}.
    """
    return {"version_id": version_id, "window_days": str(window_days), "status": "accepted"}


@router.get("/replay/{version_id}")
def get_replay(version_id: str) -> dict[str, str]:
    """GET /replay/{version_id} — retrieve latest replay report (R17, R21, R22).

    Read-only route; same payload consumed by CLI `litmus replay --window 30d` (R21).
    Full DB-backed retrieval arrives in M5-T04.

    Args:
        version_id: UUID string of the StandardVersion.

    Returns:
        Latest replay report payload (stubbed until M5-T04).
    """
    return {"version_id": version_id}


@router.get("/replay/{version_id}/case/{case_id}")
def get_replay_case_fragment(version_id: str, case_id: str) -> HTMLResponse:
    """GET /replay/{version_id}/case/{case_id} — case drill-down fragment (R17, R22).

    Returns an HTML fragment showing old/new verdict + reasoning side-by-side
    for a single case (spec §8.4 'rate → case list → single-case').
    Read-only — no write, abort, or override controls (R22).
    Full DB-backed case lookup wires in a later milestone.

    Args:
        version_id: UUID string of the StandardVersion.
        case_id:    Identifier of the individual case.

    Returns:
        HTMLResponse with data-col markers for old/new verdict + reasoning.
    """
    html = (
        f'<div class="case-fragment" data-version="{version_id}" data-case="{case_id}">'
        f'<span data-col="old-verdict">&#8212;</span>'
        f'<span data-col="new-verdict">&#8212;</span>'
        f'<span data-col="old-reasoning">&#8212;</span>'
        f'<span data-col="new-reasoning">&#8212;</span>'
        f"</div>"
    )
    return HTMLResponse(content=html)
