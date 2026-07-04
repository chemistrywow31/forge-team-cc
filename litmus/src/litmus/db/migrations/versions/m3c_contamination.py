"""M3-T03: golden_item embedding + memorization_flag columns (R10).

Adds two nullable columns to golden_item (additive, safe on a live table):
  - embedding         JSONB NULL — dense vector stored as a JSON array;
                      populated on item admission by the contamination screener.
  - memorization_flag BOOLEAN NULL — True when the memorization probe flagged
                      the item at admission; NULL = not yet screened.

No vector DB is used (design.md §"Alternatives rejected"); embeddings are
stored column-side in Postgres (design.md §"Dedicated vector DB" note).

Revision ID: m3c
Revises: m3b
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "m3c"
down_revision: str | None = "m3b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("golden_item", sa.Column("embedding", JSONB(), nullable=True))
    op.add_column(
        "golden_item",
        sa.Column("memorization_flag", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("golden_item", "memorization_flag")
    op.drop_column("golden_item", "embedding")
