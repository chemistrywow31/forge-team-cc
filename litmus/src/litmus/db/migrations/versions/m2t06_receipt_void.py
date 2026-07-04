"""M2-T06: additive columns — evidence_receipt void + approval status.

Adds:
  evidence_receipt.voided_at  TIMESTAMPTZ NULL  — set on fingerprint change (R6)
  evidence_receipt.receipt_hash  TEXT NULL       — stored hash for void-guard lookup
  approval.status             TEXT NULL DEFAULT 'recorded'
                              (pending | recorded | dismissed)

This migration is intentionally additive: no existing columns are altered and
existing approval rows receive status='recorded' via the server default.

Revision ID: m2t06
Revises: m2t02
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m2t06"
down_revision: str | None = "m2t02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- evidence_receipt: add voided_at (fingerprint-change void) + receipt_hash
    op.add_column(
        "evidence_receipt",
        sa.Column("voided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "evidence_receipt",
        sa.Column("receipt_hash", sa.Text(), nullable=True),
    )

    # --- approval: add status column; existing rows default to 'recorded'
    op.add_column(
        "approval",
        sa.Column(
            "status",
            sa.Text(),
            nullable=True,
            server_default=sa.text("'recorded'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("approval", "status")
    op.drop_column("evidence_receipt", "receipt_hash")
    op.drop_column("evidence_receipt", "voided_at")
