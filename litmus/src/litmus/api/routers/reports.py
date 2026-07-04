"""Run-report SSR router — GET /runs/{id}/report (M4-T09, R23, R22).

Routes
------
GET /runs/{run_id}/report
    Render a verdict-first Run-report HTML page (read-only; R22).
    No abort/cancel/stop control is exposed here or anywhere on report pages.

Requirements: R23 (verdict-first layout, aggregate collapsed + navigation-only);
              R22 (read-only report page — no abort control).
Source: spec-delta.md §R22 §R23; design.md §"API surface"; plan M4-T09.
Milestone: M4e.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from litmus.api.services.report_render import render_run_report

router = APIRouter(tags=["reports"])


@router.get("/runs/{run_id}/report", response_class=HTMLResponse)
def get_run_report(run_id: str) -> HTMLResponse:
    """GET /runs/{id}/report — render verdict-first Run-report (R23, R22).

    Read-only page: no abort, cancel, or stop control is rendered regardless
    of run status.  Abort is CLI-only (`litmus run abort <id>`) per R22.

    Full DB-backed result assembly arrives in M4-T09+; this skeleton wires
    the render service and confirms the route exists so the CLI can call the
    same endpoint (R21 no defense gap).

    Args:
        run_id: String identifier of the run to display.

    Returns:
        HTMLResponse with the verdict-first report page.
    """
    # Stub result — full DB lookup arrives in M4-T09 follow-on.
    # Structure mirrors the fixture used by TC-M4-23 (test_run_report.py).
    stub_result: dict[str, Any] = {
        "run_id": run_id,
        "status": "completed",
        "cost_so_far": "0.000",
        "non_negotiable_verdicts": [],
        "anomalies": [],
        "matrix": [],
        "paired_delta": None,
    }
    html = render_run_report(stub_result)
    return HTMLResponse(content=html)
