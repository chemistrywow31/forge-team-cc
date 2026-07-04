"""M3-T04: annotation_batch and annotation tables (R8).

Creates:
  - annotation_batch (id UUID PK, golden_set_id FK → golden_set.id,
      closed_at TIMESTAMP WITH TIME ZONE NULL)
  - annotation (id UUID PK, golden_item_id FK → golden_item.id,
      annotator_id TEXT NOT NULL, dimension TEXT NOT NULL,
      label TEXT NOT NULL, round INTEGER NOT NULL,
      batch_id FK → annotation_batch.id, submitted_at TIMESTAMP WITH TIME ZONE NOT NULL)

closed_at NULL means the batch is still open; κ computation is refused on open
batches at the app layer (golden/kappa.py, R8 batch-boundary-only).

Revision ID: m3d
Revises: m3c
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m3d"
down_revision: str | None = "m3c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "annotation_batch",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("golden_set_id", sa.UUID(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["golden_set_id"], ["golden_set.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "annotation",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("golden_item_id", sa.UUID(), nullable=False),
        sa.Column("annotator_id", sa.Text(), nullable=False),
        sa.Column("dimension", sa.Text(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("round", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.UUID(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["annotation_batch.id"]),
        sa.ForeignKeyConstraint(["golden_item_id"], ["golden_item.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("annotation")
    op.drop_table("annotation_batch")
