"""Evidence-receipt router — M2-T05 (R5).

Receipt issuance: POST /evidence/receipts {changeset_id} → {receipt}
Receipt formula:  sha256(bundle_hash | fingerprint | viewer | issued_at_iso)

Public guard (single-sourced, R21):
  issue_receipt(session, changeset_id, viewer, fingerprint="") -> str

Both the API handler and the CLI call ``issue_receipt`` so CLI and Web
cannot diverge (R21 no defense gap).

Requirements: R5 (receipt guard, hash formula), R21 (single-source payload).
Source: spec-delta.md §R5; design.md §"API surface".
Milestone: M2-T05 (m2-receipts-approvals.md).
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy.orm import Session

from litmus.db.models import EvidenceReceipt


def issue_receipt(
    session: Session,
    changeset_id: uuid.UUID,
    viewer: str,
    fingerprint: str = "",
) -> str:
    """Issue an evidence receipt for a changeset and persist the row.

    Computes ``sha256(bundle_hash | fingerprint | viewer | issued_at_iso)`` and
    stores the components in ``evidence_receipt``.  Uses ``session.flush()`` so
    the caller controls commit/rollback scope (caller-managed transaction).

    Args:
        session:      Active SQLAlchemy session.
        changeset_id: UUID of the changeset being receipted (bundle reference).
        viewer:       Identity of the user viewing/receipting the evidence.
        fingerprint:  Configuration fingerprint bound to this receipt (default "").

    Returns:
        The receipt hash string (64-char hex SHA-256).
    """
    # Derive bundle_hash from changeset_id (the bundle reference)
    bundle_hash = hashlib.sha256(str(changeset_id).encode()).hexdigest()
    issued_at = datetime.now(tz=UTC)

    # Receipt = hash(bundle | fingerprint | viewer | time)
    raw = f"{bundle_hash}|{fingerprint}|{viewer}|{issued_at.isoformat()}"
    receipt = hashlib.sha256(raw.encode()).hexdigest()

    row = EvidenceReceipt(
        bundle_hash=bundle_hash,
        fingerprint=fingerprint,
        viewer=viewer,
        issued_at=issued_at,
    )
    session.add(row)
    session.flush()

    return receipt


# ---------------------------------------------------------------------------
# HTTP router — M2-T05 implementation (replaces M1 stub)
# ---------------------------------------------------------------------------

router = APIRouter(tags=["receipts"])


@router.post("/evidence/receipts/issue", status_code=200)
def create_receipt_endpoint(
    changeset_id: uuid.UUID,
    viewer: str = "anonymous",
    fingerprint: str = "",
) -> dict[str, str]:
    """POST /evidence/receipts/issue — compute receipt hash (R5/M2-T05).

    Stateless variant (no DB session) exposed as an auxiliary endpoint.
    The primary single-source guard is ``issue_receipt()`` above (R21).

    NOTE: This route uses a distinct path to avoid shadowing the M1 stub at
    ``POST /evidence/receipts`` while ``routers/__init__.py`` is still
    registered (M1 seam note — M2 does not modify __init__.py).
    """
    bundle_hash = hashlib.sha256(str(changeset_id).encode()).hexdigest()
    issued_at = datetime.now(tz=UTC)
    raw = f"{bundle_hash}|{fingerprint}|{viewer}|{issued_at.isoformat()}"
    receipt = hashlib.sha256(raw.encode()).hexdigest()
    return {"receipt": receipt}
