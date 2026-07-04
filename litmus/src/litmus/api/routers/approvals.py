"""Approval guard router — M2-T05 (R5, DoD 1).

Public guard (single-sourced, R21):
  record_approval_guarded(session, payload, approved_by, produced_by) -> Approval

Enforces R5 receipt guard on every approve call:
  - 422 naming "receipt"       when receipts[] is empty
  - 422 naming "version_token" when version_token is blank
  - 422 naming "attestation"   when attestation is blank
  - 409 {actor, time}          when subject already has a recorded approval
  - Success: one Approval row flushed (caller-managed transaction)

Single id only — NO batch/bulk route registered here (R5/TC-007).

Requirements: R5 (receipt guard, 422 naming, no batch), DoD 1, R21.
Source: spec-delta.md §R5; design.md §"API surface (§8.6 contract shapes)".
Milestone: M2-T05 (m2-receipts-approvals.md).
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from litmus.api.schemas.approvals import ApproveRequest
from litmus.db.models import Approval


def record_approval_guarded(
    session: Session,
    payload: ApproveRequest,
    approved_by: str,
    produced_by: str,
) -> Approval:
    """R5 receipt guard — insert one Approval row if all guards pass.

    Single-sourced for CLI and Web (R21 no defense gap).  Uses
    ``session.flush()`` so the caller controls commit/rollback scope
    (caller-managed transaction — tests roll back on teardown).

    Args:
        session:     Active SQLAlchemy session.
        payload:     Validated ``ApproveRequest`` (single id, version_token,
                     receipts[], attestation).
        approved_by: Approver identity (from auth middleware or CLI arg).
        produced_by: Producer identity (for R1 CHECK enforcement).

    Returns:
        The persisted ``Approval`` ORM object (non-None signals success).

    Raises:
        HTTPException(409): subject already has a recorded approval (stale token).
        HTTPException(422): receipts[], version_token, or attestation missing.
    """
    # --- 409: stale version_token — subject already approved ----------------
    existing = session.execute(
        select(Approval).where(Approval.subject_id == payload.id)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "actor": existing.approved_by,
                "time": existing.created_at.isoformat(),
            },
        )

    # --- 422: missing receipt (R5) ------------------------------------------
    if not payload.receipts:
        raise HTTPException(
            status_code=422,
            detail={
                "missing": "receipt",
                "reason": "receipts[] is required — all blocker-level evidence receipts (R5)",
            },
        )

    # --- 422: missing version_token -----------------------------------------
    if not payload.version_token:
        raise HTTPException(
            status_code=422,
            detail={
                "missing": "version_token",
                "reason": "version_token is required (§8.6)",
            },
        )

    # --- 422: missing attestation -------------------------------------------
    if not payload.attestation:
        raise HTTPException(
            status_code=422,
            detail={
                "missing": "attestation",
                "reason": "attestation is required (§8.6)",
            },
        )

    # --- Write approval row (R1 CHECK enforced by DB constraint) ------------
    row = Approval(
        subject_id=payload.id,
        approved_by=approved_by,
        produced_by=produced_by,
        evidence_hash=payload.receipts[0],
        attestation=payload.attestation,
        created_at=datetime.now(tz=UTC),
    )
    try:
        session.add(row)
        session.flush()
    except IntegrityError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "approval_rejected",
                "reason": "approved_by must differ from produced_by (R1 CHECK)",
            },
        ) from exc

    return row


# ---------------------------------------------------------------------------
# HTTP router — single-id only, NO batch/bulk route (R5/TC-007)
# ---------------------------------------------------------------------------

router = APIRouter(tags=["approvals"])


@router.post("/approvals", status_code=200)
def create_approval_endpoint(
    payload: ApproveRequest,
    approved_by: str = "anonymous",
    produced_by: str = "anonymous",
) -> dict[str, str]:
    """POST /approvals — single-id approval guard (§8.6, R5, DoD 1).

    No ``/approvals/batch`` or ``/approvals/bulk`` route exists (R5/TC-007).
    The guard ``record_approval_guarded`` is the single source (R21).

    NOTE: ``approved_by`` and ``produced_by`` will move to auth middleware
    in a later milestone; they are explicit query-params here for the M2
    scaffold (auth middleware is post-M2 per design).
    """
    from litmus.api.routers import _engine  # noqa: PLC0415

    if _engine is None:
        raise HTTPException(status_code=503, detail="DB engine not initialised")
    from sqlalchemy.orm import Session as _Session  # noqa: PLC0415

    with _Session(_engine) as session:
        record_approval_guarded(session, payload, approved_by=approved_by, produced_by=produced_by)
        session.commit()
    return {"status": "approved"}
