"""M5-T03: replay_report table — N-day flip report persistence (R17, DoD 4).

Creates:
  - replay_report (id UUID PK, standard_version_id UUID FK → standard_version.id,
                   window_days INTEGER NOT NULL,
                   flip_rate FLOAT NOT NULL,
                   flip_distribution JSONB NOT NULL,
                   interception_rate_change FLOAT NOT NULL,
                   pass_to_fail_count INTEGER NOT NULL,
                   pass_to_fail_base INTEGER NOT NULL,
                   fail_to_pass_count INTEGER NOT NULL,
                   fail_to_pass_base INTEGER NOT NULL)

The publish guard (approved_direction → published) queries this table: the
transition is blocked until a row exists for the given standard_version_id.

Revision ID: m5a_replay_report
Revises: m4_event
Create Date: 2026-07-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "m5a_replay_report"
down_revision: str | None = "m4_event"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "replay_report",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("standard_version_id", sa.UUID(), nullable=False),
        sa.Column("window_days", sa.Integer(), nullable=False),
        sa.Column("flip_rate", sa.Float(), nullable=False),
        sa.Column("flip_distribution", JSONB(), nullable=False),
        sa.Column("interception_rate_change", sa.Float(), nullable=False),
        sa.Column("pass_to_fail_count", sa.Integer(), nullable=False),
        sa.Column("pass_to_fail_base", sa.Integer(), nullable=False),
        sa.Column("fail_to_pass_count", sa.Integer(), nullable=False),
        sa.Column("fail_to_pass_base", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["standard_version_id"], ["standard_version.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("replay_report")
