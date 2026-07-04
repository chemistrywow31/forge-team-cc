"""Integration tests: M3-T10r — synthetic worked-example seed (R9, Q2).

TC-M3-19: Seed idempotent (re-run mutates nothing) + provenance-tagged items.
TC-M3-20: Seeded synthetic share ≤ 40% (R9 cap).

RED anchor: ImportError on ``from litmus.golden.seed import build_synthetic_worked_example``
because ``litmus/golden/seed.py`` does not exist yet; the entire module fails to collect.
GREEN: M3-T10 ships ``litmus.golden.seed`` with ``build_synthetic_worked_example``.

Requirements: R9 (provenance NOT NULL + ≤40% synthetic cap), Q2 (synthetic worked example).
Milestone: M3 (plan/m3-seed-synthetic.md tasks M3-T10r / M3-T10).
Author: implementer, 2026-07-04.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# RED anchor — ModuleNotFoundError until M3-T10 ships seed.py.
# pytest raises a collection error for this module; exit code != 0 → RED.
# ---------------------------------------------------------------------------
from litmus.golden.seed import build_synthetic_worked_example  # noqa: E402

LITMUS_ROOT = Path(__file__).parent.parent.parent
_SYNTHETIC_CAP: float = 0.40

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def seed_db_url(pg_url: str) -> str:
    """Create a fresh side-database and run ``alembic upgrade head`` for seed tests.

    Uses a dedicated database (``seed_synthetic_test``) in the ephemeral container
    so the seed tests do not share state with other integration-test databases.
    """
    admin_engine = create_engine(pg_url)
    seed_db = "seed_synthetic_test"
    with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text(f"CREATE DATABASE {seed_db}"))  # noqa: S608
    admin_engine.dispose()

    seed_url = pg_url.rsplit("/", 1)[0] + f"/{seed_db}"
    env = {**os.environ, "DATABASE_URL": seed_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"alembic upgrade head failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return seed_url


@pytest.fixture(scope="module")
def seed_engine(seed_db_url: str) -> sa.Engine:
    """SQLAlchemy engine connected to the fresh seed-test database."""
    engine = create_engine(seed_db_url)
    yield engine
    engine.dispose()


# ---------------------------------------------------------------------------
# TC-M3-19 (idempotency + provenance tag)
# ---------------------------------------------------------------------------


def test_seed_is_idempotent(seed_engine: sa.Engine) -> None:
    """TC-M3-19a: Running the seed builder twice leaves identical row counts.

    Verifies the upsert / SELECT-then-skip pattern does not produce duplicates
    on a second invocation (idempotent seed, required by progress-management §2).
    """

    def _row_counts() -> dict[str, int]:
        with seed_engine.connect() as conn:
            return {
                "standard": conn.execute(
                    text("SELECT count(*) FROM standard")
                ).scalar_one(),
                "standard_version": conn.execute(
                    text("SELECT count(*) FROM standard_version")
                ).scalar_one(),
                "golden_set": conn.execute(
                    text("SELECT count(*) FROM golden_set")
                ).scalar_one(),
                "golden_item": conn.execute(
                    text("SELECT count(*) FROM golden_item")
                ).scalar_one(),
                "judge_config": conn.execute(
                    text("SELECT count(*) FROM judge_config")
                ).scalar_one(),
            }

    with Session(seed_engine) as session:
        build_synthetic_worked_example(session)
    counts_first = _row_counts()

    with Session(seed_engine) as session:
        build_synthetic_worked_example(session)
    counts_second = _row_counts()

    assert counts_first == counts_second, (
        f"Second seed run changed row counts — idempotency violation. "
        f"Before: {counts_first}, After: {counts_second}"
    )
    assert counts_first["golden_item"] > 0, "Seed must insert at least one golden item"


def test_seeded_items_are_synthetic_provenance(seed_engine: sa.Engine) -> None:
    """TC-M3-19b: Every seeded golden item carries a non-NULL provenance; synthetic
    items are tagged provenance='synthetic' and at least one such item is present.
    """
    with seed_engine.connect() as conn:
        rows = conn.execute(text("SELECT provenance FROM golden_item")).fetchall()

    assert rows, "Seed must insert at least one golden item"
    provenances = [r[0] for r in rows]

    assert all(p is not None for p in provenances), (
        "Every golden item must carry a non-NULL provenance column value (R9)"
    )
    assert "synthetic" in provenances, (
        "Worked example must contain at least one item with provenance='synthetic'"
    )
    valid = {"production", "expert", "synthetic"}
    invalid = [p for p in provenances if p not in valid]
    assert not invalid, f"Unknown provenance values found: {invalid}"


# ---------------------------------------------------------------------------
# TC-M3-20 (synthetic cap)
# ---------------------------------------------------------------------------


def test_seed_respects_synthetic_cap(seed_engine: sa.Engine) -> None:
    """TC-M3-20: The seeded set's synthetic share is ≤ 40% (R9 cap).

    Reuses the domain invariant from golden/provenance.py enforce_synthetic_cap;
    verified directly against the persisted row counts.
    """
    with seed_engine.connect() as conn:
        total: int = conn.execute(
            text("SELECT count(*) FROM golden_item")
        ).scalar_one()
        synthetic: int = conn.execute(
            text("SELECT count(*) FROM golden_item WHERE provenance = 'synthetic'")
        ).scalar_one()

    assert total > 0, "Seed must insert at least one golden item"
    share = synthetic / total
    assert share <= _SYNTHETIC_CAP, (
        f"Synthetic share {synthetic}/{total} ({share:.1%}) exceeds "
        f"≤{_SYNTHETIC_CAP:.0%} cap (R9)"
    )
