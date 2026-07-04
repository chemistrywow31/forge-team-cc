"""SQLAlchemy 2.0 ORM models — 14 M1-owned tables (F1 single-creator).

Tables defined here: standard, standard_version, spec_dimension, rubric,
judge_config, target_config, run, run_result, baseline, changeset, approval,
evidence_receipt, audit_record, task_queue.

NOT here (downstream migrations): golden_set, golden_item (M3-T01),
judge_calibration (M3-T02), annotation/batch/assignment (M3-T04/T05),
event (M4-T12).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Standard(Base):
    __tablename__ = "standard"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StandardVersion(Base):
    __tablename__ = "standard_version"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    standard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard.id"), nullable=False
    )
    state: Mapped[str] = mapped_column(Text, nullable=False)
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    produced_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SpecDimension(Base):
    __tablename__ = "spec_dimension"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    standard_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard_version.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    threshold: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    non_negotiable: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Rubric(Base):
    __tablename__ = "rubric"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[Any] = mapped_column(JSONB, nullable=True)


class JudgeConfig(Base):
    __tablename__ = "judge_config"
    __table_args__ = (UniqueConstraint("fingerprint"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    params: Mapped[Any] = mapped_column(JSONB, nullable=True)


class TargetConfig(Base):
    __tablename__ = "target_config"
    __table_args__ = (UniqueConstraint("fingerprint"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    config: Mapped[Any] = mapped_column(JSONB, nullable=True)


class Run(Base):
    __tablename__ = "run"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    cost_so_far: Mapped[Decimal] = mapped_column(Numeric, nullable=False)


class RunResult(Base):
    __tablename__ = "run_result"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("run.id"), nullable=False
    )
    item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    verdict: Mapped[str | None] = mapped_column(Text, nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    latency: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)


class Baseline(Base):
    __tablename__ = "baseline"
    __table_args__ = (UniqueConstraint("fingerprint"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    standard_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard_version.id"), nullable=True
    )
    target_config_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("target_config.id"), nullable=True
    )
    result_set_ref: Mapped[str | None] = mapped_column(Text, nullable=True)


class Changeset(Base):
    __tablename__ = "changeset"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    diff: Mapped[Any] = mapped_column(JSONB, nullable=True)
    state: Mapped[str] = mapped_column(Text, nullable=False)
    stat_conclusion: Mapped[Any] = mapped_column(JSONB, nullable=True)


class Approval(Base):
    """R1 oracle: CHECK(approved_by <> produced_by) rejects same-person approval."""

    __tablename__ = "approval"
    __table_args__ = (
        CheckConstraint(
            "approved_by <> produced_by",
            name="ck_approval_approved_by_ne_produced_by",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_by: Mapped[str] = mapped_column(Text, nullable=False)
    produced_by: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    attestation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EvidenceReceipt(Base):
    __tablename__ = "evidence_receipt"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    bundle_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    viewer: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditRecord(Base):
    """Append-only SHA-256 audit chain (R20)."""

    __tablename__ = "audit_record"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    prev_hash: Mapped[str] = mapped_column(Text, nullable=False)
    this_hash: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[Any] = mapped_column(JSONB, nullable=True)
    separation_of_duties: Mapped[bool] = mapped_column(Boolean, nullable=False)
    sampling_audit: Mapped[str] = mapped_column(Text, nullable=False)


class TaskQueue(Base):
    """Queue table consumed via SELECT … FOR UPDATE SKIP LOCKED."""

    __tablename__ = "task_queue"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("run.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    locked_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
