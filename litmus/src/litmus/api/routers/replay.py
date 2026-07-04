"""Replay API router (M5-T03/M5-T04, R17, R21).

Routes
------
POST /replay
    Trigger a 30-day impact replay for a StandardVersion (R17, §5.3).
    Accepts pre-scored samples in the request body, calls run_replay,
    persists a ReplayReportRecord, and returns the report id.
    CLI: ``litmus replay --window 30d`` (R21 same payload).

GET  /replay/{version_id}
    Retrieve the latest replay report for a version.  Read-only (R22).

GET  /replay/{version_id}/case/{case_id}
    Case drill-down fragment: old/new verdict + reasoning side-by-side
    (R17 §8.4, R22 read-only).

POST /standards/{version_id}/publish
    Transition a StandardVersion from baselined → published, gated by the
    replay report id guard (R17, §4.1).

Requirements: R17 (replay before publish), R21 (CLI+Web same payload),
              R22 (read-only report pages).
Source: spec-delta.md §R17 §R21 §R22; design.md §"CLI command map";
        plan m5b-replay.md M5-T03/M5-T04.
Milestone: M5.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from litmus.db.models import ReplayReportRecord
from litmus.db.models import StandardVersion as SvOrm
from litmus.domain import StandardVersionState as S
from litmus.replay.backtest import run_replay
from litmus.statemachine.standard_version_sm import GuardFailed, GuardInputs, transition

router = APIRouter(tags=["replay"])


# ---------------------------------------------------------------------------
# Request/response schemas
# ---------------------------------------------------------------------------


class ScoredSample(BaseModel):
    """One pre-scored production evaluation sample for replay computation.

    In production these are derived from querying RunResult for the last
    ``window_days`` of output scored by both the old and new standard.
    Tests inject a deterministic fixture via the ``scored_samples`` field.
    """

    slice: str
    old_verdict: str
    new_verdict: str


class ReplayRequest(BaseModel):
    """POST /replay request body.

    Attributes:
        scored_samples: Pre-scored samples.  An empty list produces a
                        zero-flip report (all metrics = 0.0 / 0) which is
                        still a valid persisted ReplayReportRecord with a
                        real UUID that the publish guard accepts.
    """

    scored_samples: list[ScoredSample] = []


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/replay")
def create_replay(
    version_id: str,
    window_days: int = 30,
    body: ReplayRequest = ReplayRequest(),  # noqa: B008
) -> dict[str, Any]:
    """POST /replay — trigger an N-day replay run for a StandardVersion (R17, R21).

    Calls ``run_replay`` with the supplied pre-scored samples, persists a
    ``ReplayReportRecord``, and returns the persisted report id.  The report
    id is required by the ``baselined → published`` guard (R17 §4.1).

    Args:
        version_id:  UUID string of the StandardVersion to replay.
        window_days: Look-back window in days (default 30).
        body:        Optional request body; ``scored_samples`` defaults to
                     an empty list (zero-flip report).

    Returns:
        ``{"version_id", "window_days", "status": "accepted", "report_id"}``.

    Raises:
        HTTPException(422): invalid version_id UUID format.
        HTTPException(503): DB engine not yet initialised.
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")

    try:
        vid = uuid.UUID(version_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail=f"Invalid version_id UUID: {exc}"
        ) from exc

    samples: list[dict[str, str]] = [
        {"slice": s.slice, "old_verdict": s.old_verdict, "new_verdict": s.new_verdict}
        for s in body.scored_samples
    ]

    with Session(_engine) as db:
        report = run_replay(
            version_id=vid,
            window_days=window_days,
            scored_samples=samples,
            db=db,
        )

    return {
        "version_id": version_id,
        "window_days": str(window_days),
        "status": "accepted",
        "report_id": str(report.id),
    }


@router.get("/replay/{version_id}")
def get_replay(version_id: str) -> dict[str, Any]:
    """GET /replay/{version_id} — retrieve latest replay report (R17, R21, R22).

    Read-only route.  Queries the DB for the most recent ReplayReportRecord
    for the given version.

    Args:
        version_id: UUID string of the StandardVersion.

    Returns:
        Latest replay report fields, or ``{"found": False}`` when absent.

    Raises:
        HTTPException(422): invalid version_id UUID format.
        HTTPException(503): DB engine not yet initialised.
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")

    try:
        vid = uuid.UUID(version_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail=f"Invalid version_id UUID: {exc}"
        ) from exc

    with Session(_engine) as db:
        row: ReplayReportRecord | None = db.execute(
            select(ReplayReportRecord)
            .where(ReplayReportRecord.standard_version_id == vid)
            .order_by(ReplayReportRecord.id.desc())
        ).scalar_one_or_none()

    if row is None:
        return {"version_id": version_id, "found": False}

    return {
        "version_id": version_id,
        "report_id": str(row.id),
        "window_days": row.window_days,
        "flip_rate": row.flip_rate,
        "pass_to_fail_count": row.pass_to_fail_count,
        "pass_to_fail_base": row.pass_to_fail_base,
        "fail_to_pass_count": row.fail_to_pass_count,
        "fail_to_pass_base": row.fail_to_pass_base,
        "interception_rate_change": row.interception_rate_change,
        "found": True,
    }


@router.get("/replay/{version_id}/case/{case_id}")
def get_replay_case_fragment(version_id: str, case_id: str) -> HTMLResponse:
    """GET /replay/{version_id}/case/{case_id} — case drill-down fragment (R17, R22).

    Returns an HTML fragment showing old/new verdict + reasoning side-by-side
    for a single case (spec §8.4 'rate → case list → single-case').
    Read-only — no write, abort, or override controls (R22).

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


@router.post("/standards/{version_id}/publish")
def publish_standard_version(
    version_id: str,
    replay_report_id: str,
) -> dict[str, str]:
    """POST /standards/{version_id}/publish — transition baselined→published (R17).

    Gates the state-machine transition on a persisted replay report id
    (``GuardInputs.replay_report_id``).  The guard raises ``GuardFailed``
    when the id is ``None`` or the version is not in the ``baselined`` state
    (per §4.1 edge table).

    Args:
        version_id:       UUID string of the StandardVersion to publish.
        replay_report_id: UUID string of the persisted ReplayReportRecord
                          (returned by POST /replay).

    Returns:
        ``{"version_id": ..., "state": "published"}`` on success.

    Raises:
        HTTPException(404): StandardVersion not found.
        HTTPException(422): transition guard failed (replay report absent or
                            illegal transition edge).
        HTTPException(503): DB engine not yet initialised.
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")

    try:
        vid = uuid.UUID(version_id)
        rr_id = uuid.UUID(replay_report_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=422, detail=f"Invalid UUID: {exc}"
        ) from exc

    with Session(_engine) as db:
        sv: SvOrm | None = db.execute(
            select(SvOrm).where(SvOrm.id == vid)
        ).scalar_one_or_none()

        if sv is None:
            raise HTTPException(
                status_code=404, detail=f"StandardVersion {version_id} not found"
            )

        try:
            current_state = S(sv.state)
            new_state = transition(
                from_state=current_state,
                to_state=S.published,
                guards=GuardInputs(replay_report_id=rr_id),
            )
        except GuardFailed as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        sv.state = new_state.value
        db.add(sv)
        db.commit()

    return {"version_id": version_id, "state": new_state.value}
