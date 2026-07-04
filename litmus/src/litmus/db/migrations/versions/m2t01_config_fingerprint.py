"""M2-T01: config fingerprint uniqueness — add server-side UUID defaults.

The UNIQUE(fingerprint) constraints on judge_config and target_config
were already created in the M1 baseline migration (0001_baseline.py).

This migration adds ``DEFAULT gen_random_uuid()`` to the ``id`` columns of
``judge_config`` and ``target_config`` so that raw SQL inserts (e.g. the
integration-test fixtures that do not go through the ORM) do not need to
supply an explicit id value.  Without this, ``NOT NULL`` on ``id`` would
block any insert that omits the column.

M1↔M2 seam note: UNIQUE already present in M1 head; only the server
default for ``id`` is added here.

Revision ID: m2t01
Revises: 0001
Create Date: 2026-07-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "m2t01"
down_revision: str | None = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add server-side UUID default so raw SQL inserts work without supplying id.
    op.alter_column(
        "judge_config",
        "id",
        server_default=sa.text("gen_random_uuid()"),
        existing_type=sa.UUID(),
        existing_nullable=False,
    )
    op.alter_column(
        "target_config",
        "id",
        server_default=sa.text("gen_random_uuid()"),
        existing_type=sa.UUID(),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "judge_config",
        "id",
        server_default=None,
        existing_type=sa.UUID(),
        existing_nullable=False,
    )
    op.alter_column(
        "target_config",
        "id",
        server_default=None,
        existing_type=sa.UUID(),
        existing_nullable=False,
    )
