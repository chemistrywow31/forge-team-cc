"""Fingerprint-change void + stale-approval dismissal — M2-T06 (R6).

Public API
----------
void_on_fingerprint_change(session, changeset_id, new_fingerprint) -> None
    Void every evidence receipt bound to ``changeset_id`` that is NOT yet
    for ``new_fingerprint``, then dismiss any pending approval holding a
    now-voided receipt.

Design notes
------------
- ``evidence_receipt.bundle_hash`` = sha256(str(changeset_id)) — the same
  formula used by ``issue_receipt`` in ``api/routers/receipts.py`` (R21 single
  source of truth for the bundle reference).
- ``evidence_receipt.receipt_hash`` is populated at INSERT by the
  ``_compute_evidence_receipt_hash`` mapper event registered in
  ``db/models.py``; this avoids a datetime-isoformat round-trip.
- Pending approvals are linked via ``approval.evidence_hash`` == receipt hash.
- Uses ``session.flush()`` (caller-managed transaction) so tests can roll back.

Requirements: R6 (fingerprint change → receipt void + dismissal).
Source: spec-delta.md §R6; design.md §"API surface" + §"Data model".
Milestone: M2-T06 (plan/m2-receipts-approvals.md).
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from litmus.db.models import Approval, EvidenceReceipt


def void_on_fingerprint_change(
    session: Session,
    changeset_id: uuid.UUID,
    new_fingerprint: str,
) -> None:
    """Void stale receipts and dismiss pending approvals on fingerprint change.

    For the given ``changeset_id``, finds every ``EvidenceReceipt`` bound to
    a fingerprint other than ``new_fingerprint`` and marks it voided
    (``voided_at`` set to ``now()``).  Any ``pending`` ``Approval`` holding a
    now-voided receipt hash is then set to ``dismissed``.

    Args:
        session:         Active SQLAlchemy session (caller-managed transaction).
        changeset_id:    UUID of the changeset whose fingerprint changed.
        new_fingerprint: The new (current) fingerprint value.

    Returns:
        None.  Changes are flushed to the DB but NOT committed — the caller
        controls the transaction boundary so that tests can roll back cleanly.
    """
    # Compute bundle_hash the same way issue_receipt does (sha256 of str(uuid)).
    bundle_hash = hashlib.sha256(str(changeset_id).encode()).hexdigest()

    now = datetime.now(tz=UTC)

    # --- Void every un-voided receipt for this bundle with a stale fingerprint
    receipts_to_void = (
        session.execute(
            select(EvidenceReceipt).where(
                EvidenceReceipt.bundle_hash == bundle_hash,
                EvidenceReceipt.fingerprint != new_fingerprint,
                EvidenceReceipt.voided_at.is_(None),
            )
        )
        .scalars()
        .all()
    )

    voided_hashes: list[str] = []
    for receipt in receipts_to_void:
        receipt.voided_at = now
        if receipt.receipt_hash:
            voided_hashes.append(receipt.receipt_hash)

    # --- Dismiss any pending approval holding a now-voided receipt -----------
    if voided_hashes:
        approvals_to_dismiss = (
            session.execute(
                select(Approval).where(
                    Approval.evidence_hash.in_(voided_hashes),
                    Approval.status == "pending",
                )
            )
            .scalars()
            .all()
        )
        for approval in approvals_to_dismiss:
            approval.status = "dismissed"

    session.flush()
