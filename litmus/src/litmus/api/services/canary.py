"""Canary service: weekly fingerprint/behavior drift detection (M4-T08, R15).

R15 (§5.1 canary + §10 judge drift): run a weekly canary and flag a
fingerprint/behavior drift as a model-change trigger.

Public API
----------
run_canary(session, *, current_fingerprint, baseline_fingerprint, baseline_id)
    -> CanaryResult
    Compare current vs baseline fingerprint.  On drift, call open_changeset
    with diff_kind='model' and return CanaryResult(drift=True, changeset_id=...).
    On no drift, return CanaryResult(drift=False, changeset_id=None).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from litmus.api.services.regression import open_changeset


@dataclass
class CanaryResult:
    """Result of a single canary drift check.

    Attributes:
        drift:        True when current_fingerprint differs from baseline_fingerprint.
        changeset_id: UUID of the created model-change ChangeSet trigger, or None.
    """

    drift: bool
    changeset_id: uuid.UUID | None = field(default=None)


def run_canary(
    session: Session,
    *,
    current_fingerprint: str,
    baseline_fingerprint: str,
    baseline_id: str,
) -> CanaryResult:
    """Compare provider fingerprint vs baseline; raise a trigger on drift (R15).

    R15 MUST: 'run a weekly canary and flag a fingerprint/behavior drift as a
    model-change trigger'.  Fixed fixture fingerprints are used in tests — no
    live provider calls are made here.

    When current_fingerprint == baseline_fingerprint: returns CanaryResult(drift=False).
    When they differ: opens a Changeset with diff_kind='model' via open_changeset
    (M4b path), returns CanaryResult(drift=True, changeset_id=<new UUID>).

    Args:
        session:              Active SQLAlchemy session; caller commits.
        current_fingerprint:  Provider fingerprint observed this canary cycle.
        baseline_fingerprint: Expected fingerprint from the Baseline record.
        baseline_id:          UUID string of the Baseline to regress against (R13).

    Returns:
        CanaryResult with drift bool and changeset_id (None when no drift).
    """
    if current_fingerprint == baseline_fingerprint:
        return CanaryResult(drift=False)

    diff_payload: dict[str, Any] = {
        "fingerprint_old": baseline_fingerprint,
        "fingerprint_new": current_fingerprint,
    }
    result = open_changeset(
        session,
        diff_kind="model",
        diff_payload=diff_payload,
        baseline_id=baseline_id,
    )
    return CanaryResult(drift=True, changeset_id=uuid.UUID(str(result["id"])))
