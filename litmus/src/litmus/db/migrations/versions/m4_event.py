"""M4-T12: event table — event-driven notification (R26).

Creates:
  - event (id UUID PK, kind TEXT NOT NULL, subject_id UUID NULL,
           due_at TIMESTAMP WITH TIME ZONE NULL,
           delivered_at TIMESTAMP WITH TIME ZONE NULL)

Kinds: approval_arrived, replay_ready, cooldown_expired, sla_overdue (R26).
This is the SOLE creator of the `event` table (F1 single-creator;
M1 baseline does not create it).

Revision ID: m4_event
Revises: m3e
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m4_event"
down_revision: str | None = "m3e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "event",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.UUID(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("event")
