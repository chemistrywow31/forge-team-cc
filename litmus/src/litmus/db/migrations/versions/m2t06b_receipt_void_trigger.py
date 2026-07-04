"""M2-T06b: DB-level backstop — BEFORE INSERT trigger on approval (R6).

Installs a PL/pgSQL trigger function and BEFORE INSERT trigger on the
``approval`` table that rejects any INSERT whose ``evidence_hash`` references
a voided evidence_receipt row (voided_at IS NOT NULL).

This backstop mirrors the ORM before_insert event at models.py:446-474 but
fires at the DB layer, closing the raw-SQL / SQLAlchemy Core bypass path
identified in code-review finding 4 (verify-phase NEEDS_WORK).

R6: a fresh receipt is required after fingerprint change; voided receipts
must not be accepted at any layer (ORM *or* raw SQL).

Revision ID: m2t06b
Revises: m5a_replay_report
Create Date: 2026-07-05
"""

from __future__ import annotations

from alembic import op

revision = "m2t06b"
down_revision: str | None = "m5a_replay_report"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Trigger function: rejects INSERT on approval when evidence_hash refers
    # to a voided evidence_receipt (voided_at IS NOT NULL).
    op.execute(
        """
        CREATE OR REPLACE FUNCTION approval_reject_voided_receipt()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.evidence_hash IS NOT NULL THEN
                IF EXISTS (
                    SELECT 1 FROM evidence_receipt
                    WHERE receipt_hash = NEW.evidence_hash
                      AND voided_at IS NOT NULL
                ) THEN
                    RAISE EXCEPTION
                        'evidence receipt is voided; fresh receipt required (R6): %',
                        NEW.evidence_hash;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    # BEFORE INSERT trigger — fires once per row before any INSERT on approval.
    op.execute(
        """
        CREATE TRIGGER approval_voided_receipt_check
            BEFORE INSERT ON approval
            FOR EACH ROW
            EXECUTE FUNCTION approval_reject_voided_receipt();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS approval_voided_receipt_check ON approval;")
    op.execute("DROP FUNCTION IF EXISTS approval_reject_voided_receipt();")
