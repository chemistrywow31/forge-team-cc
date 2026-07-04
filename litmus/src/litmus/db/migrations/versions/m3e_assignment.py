"""M3-T05: assignment table (R8 server-controlled blind dual annotation).

Creates:
  - assignment (id UUID PK, golden_set_id FK → golden_set.id,
      annotator_id TEXT NOT NULL, blind BOOLEAN NOT NULL DEFAULT TRUE,
      dispatched_at TIMESTAMP WITH TIME ZONE NOT NULL)

blind NOT NULL DEFAULT TRUE enforces that every assignment created by
assign_dual is blind; no non-blind assignment row can be written without an
explicit override (the assign_dual service never sets blind=False).

Revision ID: m3e
Revises: m3d
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m3e"
down_revision: str | None = "m3d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assignment",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("golden_set_id", sa.UUID(), nullable=False),
        sa.Column("annotator_id", sa.Text(), nullable=False),
        sa.Column(
            "blind",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["golden_set_id"], ["golden_set.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("assignment")
