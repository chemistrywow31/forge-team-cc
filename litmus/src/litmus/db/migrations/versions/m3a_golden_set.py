"""M3-T01: golden_set and golden_item tables (R9, R7).

Creates:
  - PostgreSQL ENUM type provenance_kind (production, expert, synthetic)
  - golden_set table (id UUID PK, version TEXT NOT NULL)
  - golden_item table (id UUID PK, golden_set_id FK → golden_set.id,
      provenance provenance_kind NOT NULL, ground_truth TEXT NULL,
      ground_truth_author_kind TEXT NULL, labels JSONB NULL, kappa NUMERIC NULL)

provenance NOT NULL enforces R9 at the DB layer (design.md §Data model).
ground_truth_author_kind is enforced at the app layer by golden/provenance.py (R7).

Revision ID: m3a
Revises: m2t06
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ENUM, JSONB

revision = "m3a"
down_revision: str | None = "m2t06"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create the provenance ENUM type (production | expert | synthetic).
    op.execute("CREATE TYPE provenance_kind AS ENUM ('production', 'expert', 'synthetic')")

    # golden_set: parent container for a set of GoldenItems.
    op.create_table(
        "golden_set",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("version", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # golden_item: one evaluation item; provenance NOT NULL is the R9 DB oracle.
    op.create_table(
        "golden_item",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("golden_set_id", sa.UUID(), nullable=False),
        sa.Column(
            "provenance",
            ENUM(
                "production",
                "expert",
                "synthetic",
                name="provenance_kind",
                create_type=False,  # already created above via op.execute
            ),
            nullable=False,
        ),
        sa.Column("ground_truth", sa.Text(), nullable=True),
        sa.Column("ground_truth_author_kind", sa.Text(), nullable=True),
        sa.Column("labels", JSONB(), nullable=True),
        sa.Column("kappa", sa.Numeric(), nullable=True),
        sa.ForeignKeyConstraint(["golden_set_id"], ["golden_set.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("golden_item")
    op.drop_table("golden_set")
    op.execute("DROP TYPE provenance_kind")
