"""M3-T02: judge_calibration table (R11).

Creates:
  - judge_calibration table (id UUID PK, judge_fingerprint TEXT NOT NULL,
      precision NUMERIC NULL, recall NUMERIC NULL, passed BOOL NOT NULL)

The calibration gate (assert_scorable in judge/calibration.py) checks for a
row with passed=True for the current judge_fingerprint before allowing scoring.
A new fingerprint (model/prompt/param change) produces no passing row →
scoring blocked until recalibration passes (R11).

Revision ID: m3b
Revises: m3a
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m3b"
down_revision: str | None = "m3a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "judge_calibration",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("judge_fingerprint", sa.Text(), nullable=False),
        sa.Column("precision", sa.Numeric(), nullable=True),
        sa.Column("recall", sa.Numeric(), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("judge_calibration")
