"""Integration tests: judge_config / target_config UNIQUE(fingerprint) — M2-T01r.

TC-FP-3 (R19): inserting a second row with an identical fingerprint into
    judge_config or target_config raises an IntegrityError — the DB-layer
    UNIQUE constraint is the guardian (design.md §"Data model").

Tests use an ephemeral Postgres 16 fixture (transactional, rolled back per
test; no shared state pollution between test functions).

Both tests FAIL until:
  - M2-T01 creates src/litmus/runner/fingerprint.py  ← fails HERE in RED
  - M2-T01 migration adds UNIQUE(fingerprint) to judge_config / target_config
The correct failure reason (RED state) is:
  ModuleNotFoundError: No module named 'litmus.runner'

Requirements: R19 (cross-fingerprint compare refusal; UNIQUE is the precondition).
Milestone: M2 (plan/m2-runner-baseline.md task M2-T01r).
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Generator
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy import create_engine, text

from litmus.runner.fingerprint import fingerprint  # ModuleNotFoundError until M2-T01

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent

BASE_COMPONENTS: dict[str, object] = {
    "prompt": "Judge this response carefully.",
    "model_id": "claude-3-opus-20240229",
    "model_version": "2024-02-29",
    "params": {"temperature": 0.0, "max_tokens": 256},
    "rubric_version": "v1.0.0",
    "dataset_version": "golden-v2",
    "judge_fingerprint": "cafebabe12345678",
}

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head to obtain the M1+M2 schema.

    RED: fails because alembic.ini / migrations are absent.
    GREEN: requires M1 baseline migration + M2-T01 migration (UNIQUE constraints).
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
            "alembic upgrade head failed (migration infrastructure absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture()
def db_conn(migrated_db_url: str) -> Generator[sa.engine.Connection, None, None]:
    """Per-test DB connection.  Transaction is rolled back on teardown so each
    test starts from a clean slate (idempotent; safe to re-run).
    """
    engine = create_engine(migrated_db_url)
    with engine.connect() as conn:
        yield conn
        conn.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------
# TC-FP-3a: judge_config UNIQUE(fingerprint) enforced at the DB layer
# ---------------------------------------------------------------------------


def test_duplicate_judge_config_fingerprint_raises_integrity_error(
    db_conn: sa.engine.Connection,
) -> None:
    """Given a judge_config row already present with fingerprint F,
    When a second row with the same F is inserted, Then an IntegrityError
    is raised and the duplicate row is not persisted.

    TC-FP-3 | R19 | design.md §"Data model" (judge_config fingerprint UNIQUE).
    """
    fp = fingerprint(BASE_COMPONENTS)

    db_conn.execute(
        text(
            """
            INSERT INTO judge_config (fingerprint, model, version, prompt, params)
            VALUES (:fp, 'claude-3-opus', '2024-02-29',
                    'Judge this response carefully.',
                    CAST('{"temperature": 0.0, "max_tokens": 256}' AS jsonb))
            """
        ),
        {"fp": fp},
    )

    with pytest.raises(sa.exc.IntegrityError):
        db_conn.execute(
            text(
                """
                INSERT INTO judge_config (fingerprint, model, version, prompt, params)
                VALUES (:fp, 'claude-3-opus', '2024-02-29',
                        'Judge this response carefully.',
                        CAST('{"temperature": 0.0, "max_tokens": 256}' AS jsonb))
                """
            ),
            {"fp": fp},
        )


# ---------------------------------------------------------------------------
# TC-FP-3b: target_config UNIQUE(fingerprint) enforced at the DB layer
# ---------------------------------------------------------------------------


def test_duplicate_target_config_fingerprint_raises_integrity_error(
    db_conn: sa.engine.Connection,
) -> None:
    """Given a target_config row already present with fingerprint F,
    When a second row with the same F is inserted, Then an IntegrityError
    is raised and the duplicate row is not persisted.

    TC-FP-3 | R19 | design.md §"Data model" (target_config fingerprint UNIQUE).
    """
    fp = fingerprint(BASE_COMPONENTS)

    db_conn.execute(
        text("INSERT INTO target_config (fingerprint) VALUES (:fp)"),
        {"fp": fp},
    )

    with pytest.raises(sa.exc.IntegrityError):
        db_conn.execute(
            text("INSERT INTO target_config (fingerprint) VALUES (:fp)"),
            {"fp": fp},
        )
