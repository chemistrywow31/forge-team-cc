"""Integration tests: baseline ledger append-only enforcement — M2-T02r.

TC-R19-a (R19): inserting a baseline row then attempting UPDATE or DELETE
    must be rejected at the DB layer (append-only ledger, no UPDATE/DELETE
    grant).

Tests use an ephemeral Postgres 16 fixture (transactional, rolled back per
test; no shared state pollution between test functions).

Both tests FAIL until M2-T02 creates the m2t02_baseline_append_only migration
that installs a BEFORE UPDATE/DELETE trigger (or equivalent REVOKE) on the
baseline table.

The correct failure reason (RED state) is:
    Failed: DID NOT RAISE <class 'sqlalchemy.exc.DBAPIError'>
    (UPDATE/DELETE succeed because no append-only guard exists yet)

Requirements: R19 (frozen-baseline-per-published-fingerprint; append-only
    ledger; all comparisons trace to ledger entries).
Source spec §5.4; design.md §Data model
    (baseline append-only, no UPDATE/DELETE grant).
Milestone: M2 (plan/m2-runner-baseline.md task M2-T02r).
"""

from __future__ import annotations

import os
import subprocess
import uuid
from collections.abc import Generator
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head to obtain the M1+M2 schema.

    Succeeds after M1 and M2-T01.  The append-only guard (M2-T02) may or may
    not be present — absence is what causes the tests below to fail (RED).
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
            "alembic upgrade head failed (migration infrastructure absent or broken):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture()
def db_conn(migrated_db_url: str) -> Generator[sa.engine.Connection, None, None]:
    """Per-test DB connection; transaction is rolled back on teardown so each
    test starts from a clean slate (idempotent; safe to re-run).
    """
    engine = create_engine(migrated_db_url)
    with engine.connect() as conn:
        yield conn
        conn.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------


def _insert_baseline_row(conn: sa.engine.Connection, fingerprint: str | None = None) -> str:
    """Insert one baseline row using raw SQL and return its fingerprint.

    The baseline table has no server-side UUID default on ``id`` (see
    0001_baseline.py), so an explicit UUID is supplied here.  Using raw SQL
    (not the ORM) ensures the test exercises the actual DB-layer constraint
    rather than any ORM-level guard that might be added later.
    """
    row_fp = fingerprint or ("baseline-fp-" + str(uuid.uuid4()))
    conn.execute(
        text("INSERT INTO baseline (id, fingerprint) VALUES (:id, :fp)"),
        {"id": str(uuid.uuid4()), "fp": row_fp},
    )
    return row_fp


# ---------------------------------------------------------------------------
# TC-R19-a(1): UPDATE on a baseline row must be rejected (append-only)
# ---------------------------------------------------------------------------


def test_baseline_update_rejected_by_db(db_conn: sa.engine.Connection) -> None:
    """Given a baseline row is present in the ledger,
    When an UPDATE is attempted on that row,
    Then the DB rejects the operation — the append-only guard prevents mutation.

    TC-R19-a | R19 | source spec §5.4 (append-only ledger).
    design.md §Data model (baseline append-only, no UPDATE/DELETE grant).

    RED state: fails with
        FAILED test_baseline_append_only.py::test_baseline_update_rejected_by_db
          - Failed: DID NOT RAISE <class 'sqlalchemy.exc.DBAPIError'>
    The UPDATE succeeds because no trigger/REVOKE guard exists yet (M2-T02
    implements it).
    """
    fp = _insert_baseline_row(db_conn)

    with pytest.raises(sa.exc.DBAPIError):
        db_conn.execute(
            text(
                "UPDATE baseline SET fingerprint = :new_fp"
                " WHERE fingerprint = :fp"
            ),
            {"new_fp": fp + "-mutated", "fp": fp},
        )


# ---------------------------------------------------------------------------
# TC-R19-a(2): DELETE on a baseline row must be rejected (append-only)
# ---------------------------------------------------------------------------


def test_baseline_delete_rejected_by_db(db_conn: sa.engine.Connection) -> None:
    """Given a baseline row is present in the ledger,
    When a DELETE is attempted on that row,
    Then the DB rejects the operation — the append-only ledger is immutable.

    TC-R19-a | R19 | source spec §5.4 (append-only ledger).
    design.md §Data model (baseline append-only, no UPDATE/DELETE grant).

    RED state: fails with
        FAILED test_baseline_append_only.py::test_baseline_delete_rejected_by_db
          - Failed: DID NOT RAISE <class 'sqlalchemy.exc.DBAPIError'>
    The DELETE succeeds because no trigger/REVOKE guard exists yet (M2-T02
    implements it).
    """
    fp = _insert_baseline_row(db_conn)

    with pytest.raises(sa.exc.DBAPIError):
        db_conn.execute(
            text("DELETE FROM baseline WHERE fingerprint = :fp"),
            {"fp": fp},
        )
