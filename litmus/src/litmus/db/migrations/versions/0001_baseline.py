"""M1 baseline schema: 14 M1-owned tables (F1 single-creator rule).

Revision ID: 0001
Revises:
Create Date: 2026-07-04

Tables created (M1-owned only, per DDL ownership map in m1-foundations.md):
  standard, standard_version, spec_dimension, rubric, judge_config,
  target_config, run, run_result, baseline, changeset, approval,
  evidence_receipt, audit_record, task_queue.

NOT created here (downstream single-creator):
  golden_set, golden_item  → M3-T01 (m3a_golden_set.py)
  judge_calibration        → M3-T02 (m3b_judge_calibration.py)
  annotation, batch, assignment → M3-T04/T05 (label-form migrations)
  event                    → M4-T12 (m4_event.py)

R1 oracle: approval table carries CHECK(approved_by <> produced_by).
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. standard (no FK deps)
    op.create_table(
        "standard",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 2. standard_version (→ standard)
    op.create_table(
        "standard_version",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("standard_id", sa.UUID(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=True),
        sa.Column("produced_by", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["standard_id"], ["standard.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # 3. spec_dimension (→ standard_version)
    op.create_table(
        "spec_dimension",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("standard_version_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("threshold", sa.Numeric(), nullable=True),
        sa.Column(
            "non_negotiable",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.ForeignKeyConstraint(["standard_version_id"], ["standard_version.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # 4. rubric (no FK deps)
    op.create_table(
        "rubric",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("body", JSONB(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    # 5. judge_config (no FK deps; fingerprint UNIQUE)
    op.create_table(
        "judge_config",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("version", sa.Text(), nullable=True),
        sa.Column("prompt", sa.Text(), nullable=True),
        sa.Column("params", JSONB(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fingerprint"),
    )

    # 6. target_config (no FK deps; fingerprint UNIQUE)
    op.create_table(
        "target_config",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.Column("config", JSONB(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fingerprint"),
    )

    # 7. run (no FK deps)
    op.create_table(
        "run",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "cost_so_far",
            sa.Numeric(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 8. run_result (→ run)
    op.create_table(
        "run_result",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.UUID(), nullable=False),
        sa.Column("item_id", sa.UUID(), nullable=True),
        sa.Column("verdict", sa.Text(), nullable=True),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("cost", sa.Numeric(), nullable=True),
        sa.Column("latency", sa.Numeric(), nullable=True),
        sa.ForeignKeyConstraint(["run_id"], ["run.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    # 9. baseline (→ standard_version, target_config; fingerprint UNIQUE)
    op.create_table(
        "baseline",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.Column("standard_version_id", sa.UUID(), nullable=True),
        sa.Column("target_config_id", sa.UUID(), nullable=True),
        sa.Column("result_set_ref", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["standard_version_id"], ["standard_version.id"]),
        sa.ForeignKeyConstraint(["target_config_id"], ["target_config.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fingerprint"),
    )

    # 10. changeset (no FK deps)
    op.create_table(
        "changeset",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("diff", JSONB(), nullable=True),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("stat_conclusion", JSONB(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    # 11. approval — R1 oracle: CHECK(approved_by <> produced_by)
    op.create_table(
        "approval",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("subject_id", sa.UUID(), nullable=True),
        sa.Column("approved_by", sa.Text(), nullable=False),
        sa.Column("produced_by", sa.Text(), nullable=False),
        sa.Column("evidence_hash", sa.Text(), nullable=True),
        sa.Column("attestation", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "approved_by <> produced_by",
            name="ck_approval_approved_by_ne_produced_by",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 12. evidence_receipt (no FK deps)
    op.create_table(
        "evidence_receipt",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("bundle_hash", sa.Text(), nullable=True),
        sa.Column("fingerprint", sa.Text(), nullable=True),
        sa.Column("viewer", sa.Text(), nullable=True),
        sa.Column(
            "issued_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # 13. audit_record — append-only SHA-256 hash chain (R20)
    op.create_table(
        "audit_record",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("prev_hash", sa.Text(), nullable=False),
        sa.Column("this_hash", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=True),
        sa.Column("separation_of_duties", sa.Boolean(), nullable=False),
        sa.Column("sampling_audit", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # 14. task_queue (→ run; consumed via SELECT … FOR UPDATE SKIP LOCKED)
    op.create_table(
        "task_queue",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("run_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("locked_by", sa.Text(), nullable=True),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["run_id"], ["run.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("task_queue")
    op.drop_table("audit_record")
    op.drop_table("evidence_receipt")
    op.drop_table("approval")
    op.drop_table("changeset")
    op.drop_table("baseline")
    op.drop_table("run_result")
    op.drop_table("run")
    op.drop_table("target_config")
    op.drop_table("judge_config")
    op.drop_table("rubric")
    op.drop_table("spec_dimension")
    op.drop_table("standard_version")
    op.drop_table("standard")
