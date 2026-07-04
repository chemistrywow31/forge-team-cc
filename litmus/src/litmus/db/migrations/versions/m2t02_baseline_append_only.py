"""M2-T02: baseline append-only guard — BEFORE UPDATE/DELETE trigger.

Installs a PL/pgSQL trigger function and two BEFORE triggers on the
``baseline`` table that reject any UPDATE or DELETE attempt, making the
baseline ledger append-only (R19; source spec §5.4; design.md §Data model
"baseline append-only, no UPDATE/DELETE grant").

Revision ID: m2t02
Revises: m2t01
Create Date: 2026-07-04
"""

from __future__ import annotations

from alembic import op

revision = "m2t02"
down_revision: str | None = "m2t01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Trigger function: raises an exception for any mutation on baseline.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION baseline_append_only()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'baseline table is append-only: % operations are not permitted',
                TG_OP;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    # BEFORE UPDATE trigger — fires once per affected row before any UPDATE.
    op.execute(
        """
        CREATE TRIGGER baseline_no_update
            BEFORE UPDATE ON baseline
            FOR EACH ROW
            EXECUTE FUNCTION baseline_append_only();
        """
    )

    # BEFORE DELETE trigger — fires once per affected row before any DELETE.
    op.execute(
        """
        CREATE TRIGGER baseline_no_delete
            BEFORE DELETE ON baseline
            FOR EACH ROW
            EXECUTE FUNCTION baseline_append_only();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS baseline_no_delete ON baseline;")
    op.execute("DROP TRIGGER IF EXISTS baseline_no_update ON baseline;")
    op.execute("DROP FUNCTION IF EXISTS baseline_append_only();")
