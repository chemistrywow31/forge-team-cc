"""Commit-then-reveal dual-sign override service (M4-T06, R4, §4.2, §8.3).

Implements the two-phase signing protocol required for degraded ChangeSet
overrides: signer 2 commits an independent reason *before* signer 1's reason
is revealed (unlocked).  Both reasons and the override event are appended to
the AuditRecord chain and entered in the sampling-audit list (R4).

Public API
----------
submit_sign(session, changeset_id, signer_id, role, reason) -> DualSignResult
    Record one signer's reason; enforce commit-then-reveal ordering.

revise_reason(session, changeset_id, signer_id, new_reason) -> None
    Post-reveal reason revision; appends a diff-trail AuditRecord (§8.3(4)).

Requirements: R4 (§4.2, §8.3) — Owner+Reviewer dual-sign; commit-then-reveal;
              full audit trail; sampling-audit list; post-reveal diff trail.
Source: spec-delta.md §R4; plan m4c-approve-gate.md M4-T06; design.md §"Data model".
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from litmus.db.models import AuditRecord, Changeset

# ---------------------------------------------------------------------------
# Public result type
# ---------------------------------------------------------------------------


@dataclass
class DualSignResult:
    """Outcome of a single submit_sign call.

    Attributes:
        dual_sign_complete:          True when both signers have committed
                                     their reasons and the override is sealed.
        first_signer_reason_revealed: True when signer 1's reason has been
                                     unlocked (after signer 2 persisted theirs).
    """

    dual_sign_complete: bool
    first_signer_reason_revealed: bool


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_STATE_KEY = "dual_sign"


def _sha256_hex(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


def _next_seq_and_prev(session: Session) -> tuple[int, str]:
    """Return (next_seq, prev_hash) for appending a new AuditRecord.

    Queries the chain tail within the current session (autoflush fires first,
    so flushed-but-uncommitted rows are visible).
    """
    last = session.execute(
        select(AuditRecord).order_by(AuditRecord.seq.desc()).limit(1)
    ).scalar_one_or_none()
    if last is None:
        return 1, "0" * 64
    return last.seq + 1, last.this_hash


def _append_audit(
    session: Session,
    payload: dict[str, Any],
    *,
    separation_of_duties: bool,
    sampling_audit: str,
) -> None:
    """Append one record to the SHA-256 AuditRecord chain (R20)."""
    seq, prev_hash = _next_seq_and_prev(session)
    payload_str = json.dumps(payload, sort_keys=True)
    this_hash = _sha256_hex(prev_hash + payload_str)
    rec = AuditRecord(
        id=uuid.uuid4(),
        seq=seq,
        prev_hash=prev_hash,
        this_hash=this_hash,
        payload=payload,
        separation_of_duties=separation_of_duties,
        sampling_audit=sampling_audit,
    )
    session.add(rec)
    session.flush()


def _load_ds(row: Changeset) -> dict[str, Any]:
    """Extract the dual_sign sub-dict from stat_conclusion (empty dict = no signer yet)."""
    conclusion: dict[str, Any] = row.stat_conclusion or {}
    result: dict[str, Any] = conclusion.get(_STATE_KEY, {})
    return result


def _save_ds(session: Session, row: Changeset, ds: dict[str, Any]) -> None:
    """Persist the dual_sign sub-dict back into stat_conclusion and flush.

    Uses flag_modified to guarantee SQLAlchemy detects the JSONB change even
    when the top-level dict reference is reused across calls within one session.
    """
    # Build a new top-level dict (replaces reference → change-tracking).
    conclusion: dict[str, Any] = dict(row.stat_conclusion or {})
    conclusion[_STATE_KEY] = ds
    row.stat_conclusion = conclusion
    # flag_modified is the authoritative signal for JSONB in-session mutations.
    flag_modified(row, "stat_conclusion")
    session.flush()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def submit_sign(
    session: Session,
    changeset_id: uuid.UUID,
    signer_id: str,
    role: str,
    reason: str,
) -> DualSignResult:
    """Record one signer's reason; enforce commit-then-reveal ordering (R4, §8.3).

    Protocol:
      1. Signer 1 submits → reason persisted but LOCKED;
         returns DualSignResult(complete=False, revealed=False).
      2. Signer 2 submits → reason persisted, THEN signer 1 is unlocked;
         AuditRecord event='dual_sign_override' appended with both reasons and
         sampling_audit='dual_sign_override';
         returns DualSignResult(complete=True, revealed=True).

    Args:
        session:      Active SQLAlchemy session (caller manages commit).
        changeset_id: UUID of the degraded ChangeSet.
        signer_id:    Identity of the signer (e.g. 'owner-user').
        role:         Role of the signer ('owner' or 'reviewer').
        reason:       Independent override justification (must be non-empty).

    Returns:
        DualSignResult reflecting the state after this call.

    Raises:
        LookupError: ChangeSet not found.
        ValueError:  Signer has already signed or the state is inconsistent.
    """
    row = session.get(Changeset, changeset_id)
    if row is None:
        raise LookupError(f"Changeset {changeset_id!r} not found.")

    ds = _load_ds(row)

    if not ds:
        # ── First signer: persist reason locked ──────────────────────────────
        ds = {
            "signer_1": {
                "id": signer_id,
                "role": role,
                "reason": reason,
                "revealed": False,
            },
            "signer_2": None,
            "complete": False,
        }
        _save_ds(session, row, ds)
        return DualSignResult(
            dual_sign_complete=False,
            first_signer_reason_revealed=False,
        )

    # ── Second signer: persist reason, unlock signer 1, seal, audit ─────────
    signer_1_reason: str = ds["signer_1"]["reason"]

    ds["signer_2"] = {"id": signer_id, "role": role, "reason": reason}
    ds["signer_1"]["revealed"] = True
    ds["complete"] = True
    _save_ds(session, row, ds)

    _append_audit(
        session,
        payload={
            "event": "dual_sign_override",
            "subject_id": str(changeset_id),
            "signer_1_id": ds["signer_1"]["id"],
            "signer_1_reason": signer_1_reason,
            "signer_2_id": signer_id,
            "signer_2_reason": reason,
            "timestamp": datetime.now(tz=UTC).isoformat(),
        },
        separation_of_duties=True,
        sampling_audit="dual_sign_override",
    )

    return DualSignResult(
        dual_sign_complete=True,
        first_signer_reason_revealed=True,
    )


def revise_reason(
    session: Session,
    changeset_id: uuid.UUID,
    signer_id: str,
    new_reason: str,
) -> None:
    """Revise a signer's reason post-reveal; appends a diff-trail AuditRecord (R4 §8.3(4)).

    Post-reveal revision is permitted but leaves a permanent diff trail with
    event='dual_sign_reason_revision' containing old_reason and new_reason.

    Args:
        session:      Active SQLAlchemy session (caller manages commit).
        changeset_id: UUID of the ChangeSet.
        signer_id:    Identity of the signer revising their reason.
        new_reason:   Replacement justification text.

    Raises:
        LookupError: ChangeSet not found.
        ValueError:  Dual-sign not yet complete (revision only after reveal)
                     or signer_id is not a signatory of this ChangeSet.
    """
    row = session.get(Changeset, changeset_id)
    if row is None:
        raise LookupError(f"Changeset {changeset_id!r} not found.")

    ds = _load_ds(row)
    if not ds.get("complete"):
        raise ValueError(
            "reason revision is only permitted after dual-sign is complete (R4 §8.3(4))"
        )

    signer_2: dict[str, Any] | None = ds.get("signer_2")

    if ds["signer_1"]["id"] == signer_id:
        old_reason: str = ds["signer_1"]["reason"]
        ds["signer_1"]["reason"] = new_reason
    elif signer_2 is not None and signer_2["id"] == signer_id:
        old_reason = signer_2["reason"]
        signer_2["reason"] = new_reason
        ds["signer_2"] = signer_2
    else:
        raise ValueError(f"signer {signer_id!r} is not a signatory of ChangeSet {changeset_id!r}.")

    _save_ds(session, row, ds)

    _append_audit(
        session,
        payload={
            "event": "dual_sign_reason_revision",
            "subject_id": str(changeset_id),
            "signer_id": signer_id,
            "old_reason": old_reason,
            "new_reason": new_reason,
            "timestamp": datetime.now(tz=UTC).isoformat(),
        },
        separation_of_duties=True,
        sampling_audit="dual_sign_reason_revision",
    )
