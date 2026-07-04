"""Integration tests: commit-then-reveal dual-sign override — M4-T06r.

TC-M4-04c (R4, §4.2): single signer cannot complete override —
    A degraded ChangeSet with only one signer committed MUST NOT reach 'approved'.
    Override is fully audit-trailed only after both signers are present.
TC-M4-04b / TC-024 (R4, §4.2, §8.3): commit-then-reveal protocol —
    The second signer's independent reason MUST be persisted BEFORE the first
    signer's reason is revealed (unlocked).  Both reasons + the override MUST be
    appended to the AuditRecord chain and the sampling_audit field MUST indicate
    inclusion in the sampling-audit list.
TC-M4-04b §8.3(4) post-reveal clause: revision is allowed after unlock but
    MUST leave a diff-trail AuditRecord (event='dual_sign_reason_revision').

RED: all tests fail at collection with:
    ModuleNotFoundError: No module named 'litmus.api.services.dual_sign'
M4-T06 will create services/dual_sign.py and make these tests GREEN.

Requirements:
    R4 (§4.2, §8.3) — Owner+Reviewer dual-sign; commit-then-reveal; full audit
                       trail; sampling-audit list entry; post-reveal diff trail.
Source: spec-delta.md §R4; plan m4c-approve-gate.md M4-T06r; design.md §"Data model".
Milestone: M4c.
"""

from __future__ import annotations

import os
import subprocess
import uuid
from pathlib import Path

import pytest

# RED: litmus.api.services.dual_sign does not yet exist — M4-T06 will create it.
# This top-level import causes ModuleNotFoundError at collection; ALL tests in
# this module fail for the right reason (absent service, not a test defect).
from litmus.api.services.dual_sign import DualSignResult, submit_sign  # noqa: F401
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from litmus.db.models import AuditRecord, Changeset

_LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head once per module; return the connection URL."""
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=_LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"alembic upgrade head failed:\n{result.stdout}\n{result.stderr}"
        )
    return pg_url


@pytest.fixture()
def db_session(migrated_db_url: str) -> Session:
    """Per-test session backed by ephemeral Postgres; commit within test."""
    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        yield session
    engine.dispose()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _commit_degraded_changeset(db_url: str) -> uuid.UUID:
    """Insert and commit a degraded Changeset; returns its UUID."""
    engine = create_engine(db_url)
    cs_id = uuid.uuid4()
    with Session(engine) as session:
        session.add(Changeset(id=cs_id, state="degraded", diff={"diff_kind": "prompt"}))
        session.commit()
    engine.dispose()
    return cs_id


# ---------------------------------------------------------------------------
# TC-M4-04c — single signer cannot complete override (R4, §4.2)
# ---------------------------------------------------------------------------


def test_single_signer_cannot_approve_degraded_changeset(
    db_session: Session, migrated_db_url: str
) -> None:
    """TC-M4-04c | R4 | §4.2
    Given a degraded ChangeSet,
    When only the first signer (Owner) has submitted their reason via submit_sign,
    Then dual_sign_complete MUST be False and the first signer's reason MUST remain
    locked (first_signer_reason_revealed=False).

    spec-delta §R4: 'only the first signer has signed → cannot reach approved'.
    RED: fails at collection (ModuleNotFoundError: litmus.api.services.dual_sign absent).
    """
    cs_id = _commit_degraded_changeset(migrated_db_url)

    result: DualSignResult = submit_sign(
        db_session,
        changeset_id=cs_id,
        signer_id="owner-user",
        role="owner",
        reason="Owner accepts bounded general-dimension risk",
    )

    assert not result.dual_sign_complete, (
        "Single signer MUST NOT complete the dual-sign override (R4 §4.2); "
        f"dual_sign_complete={result.dual_sign_complete!r}"
    )
    assert not result.first_signer_reason_revealed, (
        "Signer 1 reason MUST remain locked until signer 2 persists theirs "
        "(commit-then-reveal — R4 §8.3); "
        f"first_signer_reason_revealed={result.first_signer_reason_revealed!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-04b / TC-024 — commit-then-reveal + audit chain + sampling (R4, §8.3)
# ---------------------------------------------------------------------------


def test_commit_then_reveal_order_and_audit_chain_entry(
    db_session: Session, migrated_db_url: str
) -> None:
    """TC-M4-04b / TC-024 | R4 | §4.2, §8.3
    Given a degraded ChangeSet,
    When signer 1 (Owner) then signer 2 (Reviewer) each call submit_sign,
    Then:
      (a) after signer 1 only: first_signer_reason_revealed=False (still locked);
      (b) after signer 2: first_signer_reason_revealed=True (unlocked after signer 2
          persisted their reason — reveal order recorded);
      (c) an AuditRecord with event='dual_sign_override' is appended, carrying
          both signer_1_reason and signer_2_reason in its payload;
      (d) AuditRecord.sampling_audit is non-empty / non-'none' (enters the
          sampling-audit list).

    spec-delta §R4: 'second signer MUST commit an independent reason before the
    first signer's reason is revealed (commit-then-reveal)'.
    RED: fails at collection (ModuleNotFoundError: dual_sign absent).
    """
    cs_id = _commit_degraded_changeset(migrated_db_url)

    # --- Signer 1 submits — reason must stay locked ---
    r1: DualSignResult = submit_sign(
        db_session,
        changeset_id=cs_id,
        signer_id="owner-user",
        role="owner",
        reason="Owner: general degradation within acceptable risk tolerance",
    )
    # (a) reason still locked after signer 1 only
    assert not r1.first_signer_reason_revealed, (
        "After signer 1 only: reason MUST be locked (commit-then-reveal step 1 — R4 §8.3)"
    )

    # --- Signer 2 submits — their reason persisted, THEN signer 1 unlocked ---
    r2: DualSignResult = submit_sign(
        db_session,
        changeset_id=cs_id,
        signer_id="reviewer-user",
        role="reviewer",
        reason="Reviewer: regression within acceptable range, risk approved",
    )

    # (b) signer 1's reason now revealed (after signer 2 persisted theirs)
    assert r2.first_signer_reason_revealed, (
        "After signer 2 submits: signer 1's reason MUST be revealed "
        "(commit-then-reveal order — R4 §8.3); "
        f"first_signer_reason_revealed={r2.first_signer_reason_revealed!r}"
    )
    assert r2.dual_sign_complete, (
        f"After both signers: dual_sign_complete MUST be True (R4); got {r2.dual_sign_complete!r}"
    )

    # (c) AuditRecord with both reasons
    audit_rows = db_session.execute(
        select(AuditRecord).where(
            AuditRecord.payload["event"].astext == "dual_sign_override"
        )
    ).scalars().all()

    override_rec = next(
        (r for r in audit_rows if r.payload.get("subject_id") == str(cs_id)),
        None,
    )
    assert override_rec is not None, (
        "AuditRecord with event='dual_sign_override' MUST be appended "
        "(R4 §8.3 full audit trace); not found"
    )
    assert override_rec.payload.get("signer_1_reason"), (
        "override AuditRecord MUST carry signer_1_reason (R4 §8.3)"
    )
    assert override_rec.payload.get("signer_2_reason"), (
        "override AuditRecord MUST carry signer_2_reason (R4 §8.3)"
    )

    # (d) sampling_audit indicates inclusion in the sampling-audit list
    assert override_rec.sampling_audit not in ("none", ""), (
        "override AuditRecord.sampling_audit MUST indicate sampling-audit inclusion "
        f"(R4 §8.3); got {override_rec.sampling_audit!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-04b §8.3(4) — post-reveal revision leaves a diff trail (R4)
# ---------------------------------------------------------------------------


def test_post_reveal_reason_revision_leaves_diff_trail(
    db_session: Session, migrated_db_url: str
) -> None:
    """TC-M4-04b | R4 | §8.3(4)
    Given a completed dual-sign override (both signers signed, signer 1 revealed),
    When signer 1 revises their reason post-reveal,
    Then the revision is accepted but a diff-trail AuditRecord is appended with
    event='dual_sign_reason_revision', encoding the old and new reason.

    plan §8.3(4): 'post-reveal revision allowed but leaves a diff trail'.
    RED: fails at collection (ModuleNotFoundError: dual_sign absent).
    """
    from litmus.api.services.dual_sign import revise_reason  # noqa: PLC0415

    cs_id = _commit_degraded_changeset(migrated_db_url)

    submit_sign(
        db_session,
        changeset_id=cs_id,
        signer_id="owner-user",
        role="owner",
        reason="Original reason — will be revised after unlock",
    )
    submit_sign(
        db_session,
        changeset_id=cs_id,
        signer_id="reviewer-user",
        role="reviewer",
        reason="Reviewer concurs",
    )

    # Signer 1 revises post-reveal
    revise_reason(
        db_session,
        changeset_id=cs_id,
        signer_id="owner-user",
        new_reason="Revised after reflection: risk acceptance confirmed",
    )

    revision_rows = db_session.execute(
        select(AuditRecord).where(
            AuditRecord.payload["event"].astext == "dual_sign_reason_revision"
        )
    ).scalars().all()
    subject_rows = [r for r in revision_rows if r.payload.get("subject_id") == str(cs_id)]
    assert subject_rows, (
        "AuditRecord event='dual_sign_reason_revision' MUST be appended when signer "
        "revises their reason after unlock (R4 §8.3(4) diff trail); none found"
    )
