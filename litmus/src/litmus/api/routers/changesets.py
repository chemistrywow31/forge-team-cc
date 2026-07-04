"""ChangeSet trigger-matrix router (M4-T04, R13, R16).

Routes
------
POST /changesets
    Classify diff_kind per §5.1 trigger matrix, create ChangeSet in
    regression_running, dispatch full regression vs current Baseline, return
    the declared_actions for that change class.

GET /changesets/{changeset_id}/result
    Return paired-diff per slice once regression completes (synchronous in
    test mode — result stored in stat_conclusion by POST handler).

Requirements: R13 (any tracked change → ChangeSet + full regression + paired diff).
Source: spec-delta.md §R13, §5.1; design.md §"API surface"; plan M4-T04.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from litmus.api.schemas.changesets import (
    ChangeSetOpenRequest,
    ChangeSetOpenResponse,
    ChangeSetResultResponse,
    SlicePairedResult,
)
from litmus.api.services.regression import get_changeset_result, open_changeset

router = APIRouter(tags=["changesets"])


def _require_engine() -> object:
    """Return the module-level engine or raise 503."""
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")
    return _engine


@router.post("/changesets", status_code=200)
def create_changeset(payload: ChangeSetOpenRequest) -> ChangeSetOpenResponse:
    """POST /changesets — open a ChangeSet and dispatch full regression (R13, §5.1).

    Classifies diff_kind against the §5.1 trigger matrix, creates a ChangeSet in
    state 'regression_running', runs regression vs the supplied Baseline, computes
    a paired difference per slice (M4a stats), and returns the declared_actions.

    Returns:
        ChangeSetOpenResponse with status='regression_running' per §4.2.

    Raises:
        HTTPException(400): diff_kind not recognised in the §5.1 trigger matrix.
        HTTPException(404): baseline_id not found.
        HTTPException(503): DB engine not initialised.
    """
    engine = _require_engine()

    with Session(engine) as session:  # type: ignore[arg-type]
        try:
            result = open_changeset(
                session,
                diff_kind=payload.diff_kind,
                diff_payload=payload.diff_payload,
                baseline_id=payload.baseline_id,
            )
            session.commit()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ChangeSetOpenResponse(**result)


@router.get("/changesets/{changeset_id}/result", status_code=200)
def get_result(changeset_id: uuid.UUID) -> ChangeSetResultResponse:
    """GET /changesets/{id}/result — retrieve paired-diff per slice (R13).

    In the test environment the regression runs synchronously inside POST /changesets,
    so this endpoint returns the already-stored result immediately.

    Returns:
        ChangeSetResultResponse with paired_diff {slice_name: {delta, ci_lower, ci_upper}}.

    Raises:
        HTTPException(404): changeset not found.
        HTTPException(503): DB engine not initialised.
    """
    engine = _require_engine()

    with Session(engine) as session:  # type: ignore[arg-type]
        try:
            result = get_changeset_result(session, changeset_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    paired_diff: dict[str, SlicePairedResult] = {
        slice_name: SlicePairedResult(
            delta=float(slice_data["delta"]),
            ci_lower=float(slice_data["ci_lower"]),
            ci_upper=float(slice_data["ci_upper"]),
        )
        for slice_name, slice_data in result["paired_diff"].items()
    }
    return ChangeSetResultResponse(paired_diff=paired_diff)
