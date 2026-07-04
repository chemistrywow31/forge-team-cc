"""TC-M3-01: golden_item provenance NOT NULL DB constraint (R9).

RED state: ImportError at collection — GoldenItem and GoldenSet are NOT yet
defined in litmus.db.models (models.py comment: "NOT here (downstream migrations):
golden_set, golden_item (M3-T01)").

Right failure reason per the plan: ImportError / AttributeError — not a typo.

Requirement: R9 (spec-delta.md): Every GoldenItem MUST carry provenance
∈ {production, expert, synthetic}; the system MUST reject a NULL provenance.
Design: design.md §"Data model — DDL sketch": golden_item(provenance
ENUM(production,expert,synthetic) NOT NULL).
Milestone: M3 (plan/m3-goldenset-judge.md task M3-T01r).
"""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

# ----- This import FAILS until M3-T01 adds GoldenSet / GoldenItem to models.py -----
from litmus.db.models import GoldenItem, GoldenSet  # noqa: E402


# ---------------------------------------------------------------------------
# TC-M3-01: provenance=NULL rejected by DB constraint
# ---------------------------------------------------------------------------


def test_golden_item_provenance_null_raises_integrity_error(pg_url: str) -> None:
    """TC-M3-01 — provenance NOT NULL rejected at the DB layer (R9).

    Given: the golden_item table schema with provenance NOT NULL ENUM
           (production, expert, synthetic) created via ORM metadata
    When:  INSERT into golden_item with provenance = NULL
    Then:  IntegrityError is raised; no row is persisted

    The ORM metadata create_all is idempotent (checkfirst=True) so this unit
    test is self-contained and does not depend on alembic having run.
    """
    engine = sa.create_engine(pg_url)

    # Create golden_set and golden_item tables from ORM model definitions.
    # SQLAlchemy resolves FK dependencies automatically (golden_set before golden_item).
    GoldenSet.metadata.create_all(
        engine,
        tables=[GoldenSet.__table__, GoldenItem.__table__],
        checkfirst=True,
    )

    with engine.begin() as conn:
        # Insert a parent golden_set row to satisfy the FK on golden_item.
        conn.execute(
            sa.text("INSERT INTO golden_set (id, version) VALUES (gen_random_uuid(), 'v-test')")
        )
        set_row = conn.execute(
            sa.text("SELECT id FROM golden_set ORDER BY ctid DESC LIMIT 1")
        ).fetchone()
        assert set_row is not None, "Parent golden_set row must be present"
        set_id = set_row[0]

        # Attempting to insert golden_item with provenance = NULL must raise.
        with pytest.raises(IntegrityError):
            conn.execute(
                sa.text(
                    "INSERT INTO golden_item (id, golden_set_id, provenance)"
                    " VALUES (gen_random_uuid(), :set_id, NULL)"
                ),
                {"set_id": set_id},
            )

    # Verify no row leaked after the rolled-back transaction.
    with engine.connect() as conn:
        count = conn.execute(
            sa.text("SELECT count(*) FROM golden_item WHERE golden_set_id = :set_id"),
            {"set_id": set_id},
        ).scalar()
    assert count == 0, "golden_item row with NULL provenance must not be persisted"
