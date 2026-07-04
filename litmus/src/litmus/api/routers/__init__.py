"""API router — §8.6 route stubs + shared record_approval guard (S1, R21).

Route inventory (M1 scaffold):
  POST /approvals          single-id approval; NO batch route (R5/TC-007 anchor)
  POST /evidence/receipts  receipt creation stub (R5; hash computation M2)
  GET  /runs/{id}/progress run progress stub (R16; live polling M2)
  GET  /approvals          paginated list stub (R21 same payload CLI + Web)

Seam S1: ``record_approval`` is module-level and single-sourced so the CLI
(M1-T05) and the API handler cannot diverge — the R21 guard point.
Seam S2: M1 enforces R1 (same-person CHECK) only; R5 receipt/attestation guard is M2.
Seam S3: routers ship as one consolidated module in M1; M2 splits per domain.
"""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from litmus.api.schemas import (
    ApprovalRequest,
    ReceiptRequest,
    ReceiptResponse,
    RunProgress,
)
from litmus.db.models import Approval

# ---------------------------------------------------------------------------
# Engine registry — populated by create_app(); guards import-time side effects
# ---------------------------------------------------------------------------

_engine: Engine | None = None


def init_engine(url: str) -> None:
    """Initialise the module-level SQLAlchemy engine.  Called once by create_app()."""
    global _engine
    _engine = create_engine(url)


def _get_session() -> Generator[Session, None, None]:
    if _engine is None:
        raise RuntimeError("DB engine not initialised; call create_app() first.")
    with Session(_engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(_get_session)]

# ---------------------------------------------------------------------------
# Shared guard — single source for CLI + API (Seam S1)
# ---------------------------------------------------------------------------


def record_approval(session: Session, payload: ApprovalRequest) -> None:
    """Insert an Approval row; maps IntegrityError (R1 CHECK) → HTTPException 422.

    Single-source guard (Seam S1): both the ``POST /approvals`` API handler and the
    CLI ``litmus std approve`` command call this function so the R1 same-person
    rejection cannot diverge between the two surfaces (R21).

    Args:
        session: Active SQLAlchemy session (caller owns commit/rollback scope).
        payload: Validated ``ApprovalRequest`` from the API or CLI.

    Raises:
        HTTPException(422): if ``approved_by == produced_by`` (R1 DB CHECK fires).
    """
    row = Approval(
        subject_id=payload.id,
        approved_by=payload.approved_by,
        produced_by=payload.produced_by,
        evidence_hash=payload.receipts[0] if payload.receipts else None,
        attestation=payload.attestation,
        created_at=datetime.now(tz=UTC),
    )
    try:
        session.add(row)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=422,
            detail={
                "error": "approval_rejected",
                "reason": "approved_by must differ from produced_by (R1 CHECK)",
            },
        ) from exc


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter()


@router.post("/approvals", status_code=200)
def create_approval(payload: ApprovalRequest, session: SessionDep) -> dict[str, str]:
    """POST /approvals — single-id approval guard (§8.6, R1, R21).

    Deliberately no ``/approvals/batch`` route (R5/TC-007 anchor; batch is M2).
    """
    record_approval(session, payload)
    return {"status": "approved"}


@router.post("/evidence/receipts", status_code=200)
def create_receipt(payload: ReceiptRequest) -> ReceiptResponse:
    """POST /evidence/receipts — stub (R5; hash computation arrives in M2)."""
    return ReceiptResponse(receipt="stub-receipt-hash")


@router.get("/runs/{run_id}/progress", status_code=200)
def get_run_progress(run_id: uuid.UUID) -> RunProgress:
    """GET /runs/{id}/progress — stub (R16; live polling from queue arrives in M2)."""
    return RunProgress(done=0, total=0, failed=0, cost_so_far=Decimal("0"))


@router.get("/approvals", status_code=200)
def list_approvals(page: int = 1, page_size: int = 50) -> dict[str, Any]:
    """GET /approvals — paginated list stub (R21 same payload CLI + Web)."""
    return {"items": [], "page": page, "page_size": page_size, "total": 0}
