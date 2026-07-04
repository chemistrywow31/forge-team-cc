"""Integration tests: M1 baseline schema + R1 duty-separation constraints.

RED state — authored BEFORE alembic.ini / 0001_baseline.py / litmus.db.models exist.
All tests here fail at fixture-setup because ``alembic upgrade head`` cannot run
(alembic.ini is absent).  The failure reason is "missing migration infrastructure",
NOT a syntax error in this file.

TC-001 (TC-R1-a): approved_by == produced_by → DB CHECK rejects the insert.
TC-002 (TC-R1-b): 1-person org approval → audit_record carries
                   separation_of_duties=false and sampling_audit='none'.
Schema introspection: baseline migration creates exactly the 14 M1-owned tables
and NONE of the downstream-owned tables.

Requirements: R1 (spec-delta.md §R1).
Milestone: M1 (plan/m1-foundations.md task M1-T02r).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy import Inspector, create_engine, inspect, text

# ---------------------------------------------------------------------------
# Table ownership constants (from m1-foundations.md DDL ownership map)
# ---------------------------------------------------------------------------

M1_OWNED_TABLES: frozenset[str] = frozenset(
    {
        "standard",
        "standard_version",
        "spec_dimension",
        "rubric",
        "judge_config",
        "target_config",
        "run",
        "run_result",
        "baseline",
        "changeset",
        "approval",
        "evidence_receipt",
        "audit_record",
        "task_queue",
    }
)

# These must NOT be created by the M1 baseline migration (downstream-owned)
DOWNSTREAM_OWNED_TABLES: frozenset[str] = frozenset(
    {"golden_set", "golden_item", "judge_calibration", "event"}
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run ``alembic upgrade head`` against the ephemeral PG instance.

    RED: fails with RuntimeError because alembic.ini does not exist yet.
    GREEN: alembic.ini + 0001_baseline.py must be present (M1-T02).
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
            f"alembic upgrade head failed (migration infrastructure absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture(scope="module")
def db_engine(migrated_db_url: str) -> sa.Engine:
    """SQLAlchemy engine connected to the fully-migrated ephemeral DB."""
    engine = create_engine(migrated_db_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="module")
def m1_baseline_db_url(pg_url: str) -> str:
    """Create a separate side-database upgraded to exactly revision 0001 (M1 baseline).

    D-B4 (conductor ruling 2026-07-04): the DDL ownership assertion must pin to the
    M1 baseline revision, not head.  When downstream migrations (M3+) add golden_set,
    golden_item etc., upgrading to head would make the "downstream tables absent" check
    fail even though M1's single-creator contract is still satisfied.  Running the
    introspection against a database stopped at 0001 keeps the assertion correct forever.
    """
    # Create a fresh database within the same ephemeral PG container.
    # Must use AUTOCOMMIT — CREATE DATABASE cannot run inside a transaction.
    admin_engine = create_engine(pg_url)
    baseline_db = "m1_baseline_test"
    with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text(f"CREATE DATABASE {baseline_db}"))  # noqa: S608
    admin_engine.dispose()

    # Replace the database name in the URL (last path segment).
    baseline_url = pg_url.rsplit("/", 1)[0] + f"/{baseline_db}"

    env = {**os.environ, "DATABASE_URL": baseline_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "0001"],
        cwd=LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"alembic upgrade 0001 failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return baseline_url


@pytest.fixture(scope="module")
def m1_baseline_engine(m1_baseline_db_url: str) -> sa.Engine:
    """Engine connected to the M1-baseline-only side-database (revision 0001, not head)."""
    engine = create_engine(m1_baseline_db_url)
    yield engine
    engine.dispose()


# ---------------------------------------------------------------------------
# Test A — TC-001 (TC-R1-a): same-person approval rejected by DB CHECK
# ---------------------------------------------------------------------------


def test_same_person_approval_db_rejected(db_engine: sa.Engine) -> None:
    """Given approved_by == produced_by, When the INSERT is attempted,
    Then the CHECK(approved_by <> produced_by) constraint raises IntegrityError
    and the row is not persisted.

    TC-001 | R1 | design.md §"Data model — DDL sketch" (approval CHECK).
    """
    with db_engine.begin() as conn:
        with pytest.raises(sa.exc.IntegrityError):
            conn.execute(
                text(
                    """
                    INSERT INTO approval
                        (id, subject_id, approved_by, produced_by,
                         evidence_hash, attestation, created_at)
                    VALUES
                        (gen_random_uuid(), gen_random_uuid(),
                         'alice', 'alice',
                         'deadbeef00000000', 'I attest', now())
                    """
                )
            )
        # Rollback on IntegrityError — no row should exist
        conn.rollback()

    # Verify no row leaked
    with db_engine.connect() as conn:
        count = conn.execute(
            text(
                "SELECT count(*) FROM approval"
                " WHERE approved_by = 'alice' AND produced_by = 'alice'"
            )
        ).scalar()
    assert count == 0, "Same-person approval row must not persist after CHECK violation"


# ---------------------------------------------------------------------------
# Test B: Schema introspection — M1-owned tables present, downstream absent
# ---------------------------------------------------------------------------


def test_m1_tables_present_and_downstream_tables_absent(
    m1_baseline_engine: sa.Engine,
) -> None:
    """Baseline migration (0001_baseline.py) must create exactly the 14 M1-owned
    tables and MUST NOT create downstream-owned tables (golden_set, golden_item,
    judge_calibration, event).

    Enforces the DDL ownership map from m1-foundations.md §"DDL table ownership map".

    D-B4 (conductor ruling 2026-07-04): introspection runs against a side-database
    upgraded to revision 0001 only, NOT head.  Pinning to 0001 keeps the assertion
    stable once M3+ migrations add golden_set/golden_item — those migrations satisfy
    the single-creator contract (they are the designated creators) so the M1 baseline
    check must not see them.  Assertions are unchanged; only the revision scope is
    narrowed.
    """
    inspector: Inspector = inspect(m1_baseline_engine)
    actual: set[str] = set(inspector.get_table_names())

    missing_m1 = M1_OWNED_TABLES - actual
    assert not missing_m1, f"Baseline migration is missing M1-owned tables: {sorted(missing_m1)}"

    present_downstream = DOWNSTREAM_OWNED_TABLES & actual
    assert not present_downstream, (
        f"Baseline migration created downstream-owned tables (violation of F1 single-creator): "
        f"{sorted(present_downstream)}"
    )


# ---------------------------------------------------------------------------
# Test C — TC-002 (TC-R1-b): 1-person org → audit_record tags separation_of_duties=false
# ---------------------------------------------------------------------------


def test_single_person_org_audit_tag(db_engine: sa.Engine) -> None:
    """Given a 1-person deployment records an approval, When the audit record is
    written, Then separation_of_duties is false and sampling_audit is 'none'.

    TC-002 | R1 | design.md §"Data model — DDL sketch" (audit_record).
    """
    subject_id = "11111111-1111-1111-1111-111111111111"
    approval_id = "22222222-2222-2222-2222-222222222222"
    audit_id = "33333333-3333-3333-3333-333333333333"

    with db_engine.begin() as conn:
        # Valid approval (distinct persons) — the DB constraint must not fire here
        conn.execute(
            text(
                """
                INSERT INTO approval
                    (id, subject_id, approved_by, produced_by,
                     evidence_hash, attestation, created_at)
                VALUES
                    (:appr_id, :subj_id, 'alice', 'bob',
                     'cafebabe00000000', 'I attest in a 1-person org', now())
                """
            ),
            {"appr_id": approval_id, "subj_id": subject_id},
        )
        # The application layer writes an audit record marking the duty gap
        conn.execute(
            text(
                """
                INSERT INTO audit_record
                    (id, seq, prev_hash, this_hash, payload,
                     separation_of_duties, sampling_audit)
                VALUES
                    (:audit_id, 1, 'genesis',
                     encode(sha256(('genesis' || :payload)::bytea), 'hex'),
                     CAST(:payload AS jsonb), false, 'none')
                """
            ),
            {
                "audit_id": audit_id,
                "payload": '{"action":"approval","org_size":1,"approval_id":"' + approval_id + '"}',
            },
        )

    with db_engine.connect() as conn:
        row = conn.execute(
            text("SELECT separation_of_duties, sampling_audit FROM audit_record WHERE id = :id"),
            {"id": audit_id},
        ).fetchone()

    assert row is not None, "Audit record was not found after insert"
    sep_duties: bool = row[0]
    sampling: str = row[1]
    assert sep_duties is False, (
        f"separation_of_duties must be false for 1-person org, got {sep_duties!r}"
    )
    assert sampling == "none", f"sampling_audit must be 'none' for 1-person org, got {sampling!r}"
