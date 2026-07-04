"""Integration test: fingerprint-change void + stale-approval dismissal — M2-T06r.

TC-008 (R6): Given a pending approval holding receipt r for fingerprint f,
    When the fingerprint changes to f', Then r is voided (voided_at set), the
    pending approval is dismissed, and a subsequent approve call with r is
    rejected (fresh receipt required for f').

RED state — all tests fail at collection time with:
    ModuleNotFoundError: No module named 'litmus.runner.receipts'
(M2-T06 creates src/litmus/runner/receipts.py with void_on_fingerprint_change;
 its migration m2t06_receipt_void.py adds evidence_receipt.voided_at and
 approval.status columns; this file is the RED harness).

Requirements: R6 (fingerprint change voids receipts + dismisses approval).
Source: spec-delta.md §R6; design.md §"API surface" (fingerprint change →
  receipt void + in-progress approval dismissed) + §"Data model"
  (evidence_receipt, approval).
Milestone: M2 (plan/m2-receipts-approvals.md task M2-T06r).
"""

from __future__ import annotations

import os
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# RED anchor — module-level import from the not-yet-created runner.receipts.
# pytest reports the entire module as a collection error with:
#   ModuleNotFoundError: No module named 'litmus.runner.receipts'
# All tests below are therefore RED until M2-T06 creates the module.
# ---------------------------------------------------------------------------
from litmus.runner.receipts import void_on_fingerprint_change  # RED anchor

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run ``alembic upgrade head`` — requires M1 + M2-T05 + M2-T06 schema.

    M2-T06's migration (m2t06_receipt_void.py) must be present for this
    fixture to succeed; in RED state the module-level import fails first.
    """
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed (M2-T06 migration absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture()
def db_session(migrated_db_url: str):
    """Per-test SQLAlchemy Session; transaction rolled back on teardown.

    Guard functions called in tests MUST NOT call session.commit() internally
    (caller-managed transaction scope) so that rollback on teardown is
    effective and tests remain idempotent.
    """
    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        yield session
        session.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------
# TC-008 — fingerprint change voids receipt + dismisses pending approval (R6)
# ---------------------------------------------------------------------------


def test_fingerprint_change_voids_receipts_and_dismisses_approval(
    db_session: Session,
) -> None:
    """Given a pending approval holding receipt r for fingerprint f,
    When the fingerprint changes to f',
    Then r is voided (voided_at set), the pending approval is dismissed,
    and a subsequent approve call with r is rejected (fresh receipt required).

    TC-008 | R6 | spec-delta §R6 | M2-T06r.
    Observable behaviour only: voided_at timestamp, dismissed status, 422 on stale r.
    """
    from litmus.api.routers.approvals import record_approval_guarded
    from litmus.api.routers.receipts import issue_receipt
    from litmus.api.schemas.approvals import ApproveRequest
    from litmus.db.models import Approval, EvidenceReceipt

    changeset_id = uuid.uuid4()
    fingerprint_f = "fp-original-f"
    fingerprint_f_prime = "fp-changed-f-prime"

    # --- Given: issue receipt r bound to fingerprint f ----------------------
    receipt_hash = issue_receipt(
        db_session,
        changeset_id=changeset_id,
        viewer="reviewer",
        fingerprint=fingerprint_f,
    )

    # Retrieve the persisted EvidenceReceipt row
    receipt_row = db_session.execute(
        select(EvidenceReceipt).where(
            EvidenceReceipt.fingerprint == fingerprint_f,
        )
    ).scalar_one()

    assert receipt_row.voided_at is None, (
        "Pre-condition: receipt must NOT be voided before fingerprint change"
    )

    # --- Given: open a pending approval holding receipt r ------------------
    # approval.status is added by M2-T06 migration (pending|recorded|dismissed)
    approval_row = Approval(
        subject_id=uuid.uuid4(),
        approved_by="reviewer",
        produced_by="author",
        evidence_hash=receipt_hash,
        attestation="In-flight approval pending fingerprint-f review",
        created_at=datetime.now(tz=UTC),
        status="pending",  # M2-T06 additive column
    )
    db_session.add(approval_row)
    db_session.flush()

    assert approval_row.status == "pending", (
        "Pre-condition: approval must start in 'pending' state"
    )

    # --- When: fingerprint changes from f to f' ----------------------------
    void_on_fingerprint_change(db_session, changeset_id, fingerprint_f_prime)

    # Refresh ORM objects to see writes made by void_on_fingerprint_change
    db_session.refresh(receipt_row)
    db_session.refresh(approval_row)

    # --- Then: r is voided (voided_at is set) ------------------------------
    assert receipt_row.voided_at is not None, (
        "Receipt r must be voided (voided_at set) when fingerprint changes "
        f"from {fingerprint_f!r} to {fingerprint_f_prime!r} "
        "(R6 spec §8.3 'fingerprint change → receipt void')"
    )

    # --- Then: pending approval is dismissed --------------------------------
    assert approval_row.status == "dismissed", (
        "Pending approval holding voided receipt r must be dismissed on "
        "fingerprint change (R6 stale-review dismissal analogue); "
        f"got status={approval_row.status!r}"
    )

    # --- Then: subsequent approve with voided r → 422 (fresh receipt needed)
    stale_payload = ApproveRequest(
        id=uuid.uuid4(),
        version_token="vt-stale-r-001",
        receipts=[receipt_hash],  # voided receipt — must be rejected
        attestation="Attempting approval with a now-voided receipt",
    )
    with pytest.raises(HTTPException) as exc_info:
        record_approval_guarded(
            db_session,
            stale_payload,
            approved_by="second-reviewer",
            produced_by="author",
        )

    exc = exc_info.value
    assert exc.status_code == 422, (
        f"Voided receipt must yield HTTP 422 (fresh receipt required for "
        f"{fingerprint_f_prime!r}); got {exc.status_code}"
    )
    detail_str = str(exc.detail).lower()
    assert (
        "receipt" in detail_str
        or "void" in detail_str
        or "invalid" in detail_str
        or "stale" in detail_str
    ), (
        "422 detail for voided receipt must mention 'receipt', 'void', "
        f"'invalid', or 'stale'; got {exc.detail!r}"
    )
