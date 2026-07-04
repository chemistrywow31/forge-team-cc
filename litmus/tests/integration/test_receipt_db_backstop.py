"""Integration test: DB-level backstop for voided-receipt Approval bypass — verify-phase FIX-4.

TC-R6-DB (R6): Given an evidence_receipt row marked voided (voided_at IS NOT NULL),
    When a raw-SQL INSERT on approval references that receipt's hash (bypassing
    the ORM before_insert event at models.py:446-474),
    Then the DB itself rejects it (trigger or DB-level constraint).

RED state — currently FAILS because the ORM `before_insert` guard is the ONLY
enforcement layer; raw-SQL / Core inserts bypass it and SUCCEED.
The DB trigger backstop is the fix that makes this test GREEN.

Requirements: R6 (receipt void enforced at DB layer, not just ORM layer).
Source: code-review finding 4 (verify-phase NEEDS_WORK); spec-delta §R6.
Milestone: verify-phase FIX-4.
"""

from __future__ import annotations

import os
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Module-scoped migration fixture (idempotent — alembic skips already-applied)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def _migrated_url_backstop(pg_url: str) -> str:
    """Run alembic upgrade head once per module."""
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
            f"alembic upgrade head failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


# ---------------------------------------------------------------------------
# TC-R6-DB: raw-SQL bypass must be rejected by the DB (trigger backstop)
# ---------------------------------------------------------------------------


def test_raw_sql_voided_receipt_approval_rejected_by_db(
    _migrated_url_backstop: str,
) -> None:
    """Given a voided evidence_receipt, When a raw-SQL INSERT on approval references
    that voided receipt_hash (ORM guard bypassed), Then the DB rejects it.

    Failure reason when RED: DID NOT RAISE <class 'sqlalchemy.exc.DBAPIError'>
    (no trigger exists; raw INSERT succeeds at the DB layer).

    TC-R6-DB | R6 | verify-phase FIX-4 | code-review finding 4.
    """
    engine = create_engine(_migrated_url_backstop)
    voided_hash = f"void-backstop-{uuid.uuid4().hex}"

    # Commit the voided receipt row first so the second transaction sees it.
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO evidence_receipt"
                " (id, bundle_hash, fingerprint, viewer, issued_at, voided_at, receipt_hash)"
                " VALUES (:id, :bh, :fp, :viewer, :iat, :vat, :rh)"
            ),
            {
                "id": str(uuid.uuid4()),
                "bh": "bundle-hash-backstop",
                "fp": "fp-backstop-orig",
                "viewer": "backstop-reviewer",
                "iat": datetime.now(tz=UTC).isoformat(),
                "vat": datetime.now(tz=UTC).isoformat(),  # voided
                "rh": voided_hash,
            },
        )

    # Raw-SQL INSERT on approval referencing the voided receipt.
    # Bypasses models.py:446-474 ORM before_insert event entirely.
    # DB trigger backstop MUST reject this (GREEN).
    # Currently no trigger → INSERT succeeds → DID NOT RAISE (RED failure reason).
    with pytest.raises(DBAPIError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO approval"
                    " (id, subject_id, approved_by, produced_by,"
                    "  evidence_hash, attestation, created_at)"
                    " VALUES (:id, :sid, :ab, :pb, :eh, :att, :cat)"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "sid": str(uuid.uuid4()),
                    "ab": "backstop-approver",
                    "pb": "backstop-author",
                    "eh": voided_hash,  # voided receipt — DB must reject
                    "att": "raw-SQL bypass attempt (TC-R6-DB)",
                    "cat": datetime.now(tz=UTC).isoformat(),
                },
            )

    engine.dispose()
