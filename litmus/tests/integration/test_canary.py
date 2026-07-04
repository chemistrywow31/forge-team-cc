"""Integration tests: weekly canary — fingerprint/behavior drift detection (M4-T08r).

TC-M4-15 (R15): Given a provider silently upgrades (current fingerprint differs from
                 baseline), When run_canary is called with the drifted fingerprint,
                 Then CanaryResult.drift is True and a model-change ChangeSet trigger is raised.
                 Given the fingerprint matches baseline (no drift), When run_canary is called,
                 Then CanaryResult.drift is False and no ChangeSet is created.

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.services.canary'
(M4-T08 creates src/litmus/api/services/canary.py and
src/litmus/workers/canary_worker.py; this file is the RED harness.)

Requirements: R15 (§5.1 canary row + §10 judge drift).
Source: spec-delta.md §R15; plan m4d-canary-smoke.md M4-T08r.
Milestone: M4d.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# RED anchor — this module does not exist until M4-T08 creates it.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.services.canary'
# ---------------------------------------------------------------------------
from litmus.api.services.canary import run_canary  # RED anchor  # noqa: F401

_LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head and return the connection URL."""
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
            "alembic upgrade head failed:\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture()
def baseline_id(migrated_db_url: str) -> str:
    """Seed a Baseline row; return str(id)."""
    from litmus.api.services.regression import seed_test_baseline

    return seed_test_baseline(migrated_db_url)


# ---------------------------------------------------------------------------
# TC-M4-15 scenario A — fingerprint drift → trigger raised (R15)
# ---------------------------------------------------------------------------


def test_canary_flags_silent_provider_upgrade_and_raises_trigger(
    migrated_db_url: str,
    baseline_id: str,
) -> None:
    """Given a provider silently upgrades (current fingerprint differs from baseline),
    When run_canary is called with the drifted fingerprint,
    Then CanaryResult.drift is True and a model-change ChangeSet trigger is raised.

    TC-M4-15 | R15 | spec §5.1 canary + §10 judge drift | M4-T08r.
    R15 MUST: 'run a weekly canary and flag a fingerprint/behavior drift as a
    model-change trigger'.  Fixed fixture provider fingerprints — no live provider calls.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from litmus.db.models import Changeset

    baseline_fp = "fp-base-aaaa1111"
    drifted_fp = "fp-drifted-zzzz9999"  # differs from baseline → drift detected

    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        result = run_canary(
            session,
            current_fingerprint=drifted_fp,
            baseline_fingerprint=baseline_fp,
            baseline_id=baseline_id,
        )
        session.commit()

    assert result.drift is True, (
        "run_canary must flag drift when current_fingerprint differs from "
        "baseline_fingerprint (R15 §5.1 canary)"
    )
    assert result.changeset_id is not None, (
        "run_canary must raise a regression trigger (ChangeSet) when drift is "
        "detected (R15)"
    )

    with Session(engine) as session:
        row = session.get(Changeset, result.changeset_id)
    assert row is not None, (
        f"ChangeSet {result.changeset_id!r} must exist in DB after drift trigger"
    )
    assert row.diff.get("diff_kind") == "model", (
        "Canary drift trigger must use diff_kind='model' (silent provider upgrade "
        "→ model change; R15 §5.1 trigger matrix)"
    )
    engine.dispose()


# ---------------------------------------------------------------------------
# TC-M4-15 scenario B — no drift → no trigger (R15 stable-case inverse)
# ---------------------------------------------------------------------------


def test_canary_no_drift_raises_no_trigger(
    migrated_db_url: str,
    baseline_id: str,
) -> None:
    """Given the current fingerprint matches the baseline (no drift),
    When run_canary is called,
    Then CanaryResult.drift is False and no ChangeSet trigger is raised.

    TC-M4-15 | R15 | spec §5.1 canary | M4-T08r (stable-case inverse).
    No drift means no regression trigger — stable provider must not generate noise.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    same_fp = "fp-stable-same-bbbb2222"

    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        result = run_canary(
            session,
            current_fingerprint=same_fp,
            baseline_fingerprint=same_fp,
            baseline_id=baseline_id,
        )
        session.commit()

    assert result.drift is False, (
        "run_canary must report no drift when fingerprints match (R15 stable case)"
    )
    assert result.changeset_id is None, (
        "run_canary must NOT raise a ChangeSet trigger when there is no drift (R15)"
    )
    engine.dispose()
