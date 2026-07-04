"""SQLAlchemy 2.0 ORM models — 14 M1-owned tables (F1 single-creator).

Tables defined here: standard, standard_version, spec_dimension, rubric,
judge_config, target_config, run, run_result, baseline, changeset, approval,
evidence_receipt, audit_record, task_queue.

NOT here (downstream migrations): golden_set, golden_item (M3-T01),
judge_calibration (M3-T02), annotation/batch/assignment (M3-T04/T05),
event (M4-T12).

M2-T06 additions (R6 stale-receipt void):
  EvidenceReceipt.voided_at  — set on fingerprint change
  EvidenceReceipt.receipt_hash — stored hash; populated by before_insert event
  Approval.status             — pending | recorded | dismissed
  Two SQLAlchemy mapper events enforce the R6 guard at the ORM layer so that
  any caller (API or test) that attempts to INSERT an Approval with a voided
  receipt gets HTTPException(422) without requiring a guard in every call-site.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Standard(Base):
    __tablename__ = "standard"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StandardVersion(Base):
    __tablename__ = "standard_version"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    standard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard.id"), nullable=False
    )
    state: Mapped[str] = mapped_column(Text, nullable=False)
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    produced_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SpecDimension(Base):
    __tablename__ = "spec_dimension"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    standard_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard_version.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    threshold: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    non_negotiable: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Rubric(Base):
    __tablename__ = "rubric"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[Any] = mapped_column(JSONB, nullable=True)


class JudgeConfig(Base):
    __tablename__ = "judge_config"
    __table_args__ = (UniqueConstraint("fingerprint"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    params: Mapped[Any] = mapped_column(JSONB, nullable=True)


class TargetConfig(Base):
    __tablename__ = "target_config"
    __table_args__ = (UniqueConstraint("fingerprint"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    config: Mapped[Any] = mapped_column(JSONB, nullable=True)


class Run(Base):
    __tablename__ = "run"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    cost_so_far: Mapped[Decimal] = mapped_column(Numeric, nullable=False)


class RunResult(Base):
    __tablename__ = "run_result"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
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

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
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

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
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

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subject_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_by: Mapped[str] = mapped_column(Text, nullable=False)
    produced_by: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    attestation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # M2-T06 additive column (pending | recorded | dismissed); existing rows default to 'recorded'
    status: Mapped[str | None] = mapped_column(
        Text, nullable=True, server_default=text("'recorded'")
    )


class EvidenceReceipt(Base):
    __tablename__ = "evidence_receipt"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bundle_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    viewer: Mapped[str | None] = mapped_column(Text, nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # M2-T06 additive columns (R6 void support)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    receipt_hash: Mapped[str | None] = mapped_column(Text, nullable=True)


class AuditRecord(Base):
    """Append-only SHA-256 audit chain (R20)."""

    __tablename__ = "audit_record"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    prev_hash: Mapped[str] = mapped_column(Text, nullable=False)
    this_hash: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[Any] = mapped_column(JSONB, nullable=True)
    separation_of_duties: Mapped[bool] = mapped_column(Boolean, nullable=False)
    sampling_audit: Mapped[str] = mapped_column(Text, nullable=False)


class TaskQueue(Base):
    """Queue table consumed via SELECT … FOR UPDATE SKIP LOCKED."""

    __tablename__ = "task_queue"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("run.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(Text, nullable=False)
    locked_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# M3-T01 models: golden_set / golden_item (R9, R7)
# ---------------------------------------------------------------------------


class GoldenSet(Base):
    """Parent container for a set of GoldenItems (M3-T01, R9)."""

    __tablename__ = "golden_set"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version: Mapped[str] = mapped_column(Text, nullable=False)


class GoldenItem(Base):
    """A single evaluation item in a GoldenSet (M3-T01, R9, R7).

    provenance NOT NULL TEXT ∈ {production, expert, synthetic} — R9 DB oracle.
    The migration (m3a_golden_set.py) creates a native PostgreSQL ENUM type for
    production; tests use create_all which materialises Text NOT NULL (sufficient
    to enforce the NULL-rejection tested by TC-M3-01).
    ground_truth_author_kind restricts writers at the app layer (R7).

    M3-T03 additions (R10 contamination screen):
      embedding         — dense vector stored as JSONB array; populated on
                          admission by the contamination screener.
      memorization_flag — True iff the memorization probe flagged this item
                          during its admission screen; NULL = not yet screened.
    """

    __tablename__ = "golden_item"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    golden_set_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("golden_set.id"), nullable=False
    )
    provenance: Mapped[str] = mapped_column(Text, nullable=False)
    ground_truth: Mapped[str | None] = mapped_column(Text, nullable=True)
    ground_truth_author_kind: Mapped[str | None] = mapped_column(Text, nullable=True)
    labels: Mapped[Any] = mapped_column(JSONB, nullable=True)
    kappa: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    # M3-T03 additive columns (R10 contamination screen)
    embedding: Mapped[Any] = mapped_column(JSONB, nullable=True)
    memorization_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)


# ---------------------------------------------------------------------------
# M3-T04 models: annotation_batch / annotation (R8)
# ---------------------------------------------------------------------------


class AnnotationBatch(Base):
    """A closed annotation round for a GoldenSet (M3-T04, R8).

    closed_at NULL means the batch is still open; κ computation is refused
    on open batches (R8 batch-boundary-only).
    """

    __tablename__ = "annotation_batch"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    golden_set_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("golden_set.id"), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Annotation(Base):
    """One annotator's label for one golden item on one dimension (M3-T04, R8).

    Labels are stored as a scalar ``label`` column (not JSONB) so the κ
    computation can group and compare them without deserialization.
    round: annotation round number (1-indexed) within the batch.
    """

    __tablename__ = "annotation"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    golden_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("golden_item.id"), nullable=False
    )
    annotator_id: Mapped[str] = mapped_column(Text, nullable=False)
    dimension: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    round: Mapped[int] = mapped_column(Integer, nullable=False)
    batch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("annotation_batch.id"), nullable=False
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ---------------------------------------------------------------------------
# M3-T05 model: assignment (R8 server-controlled blind dual annotation)
# ---------------------------------------------------------------------------


class AssignmentRecord(Base):
    """A server-created annotator assignment for blind dual annotation (M3-T05, R8).

    blind is NOT NULL DEFAULT TRUE — every assignment created by assign_dual
    is blind; the DB enforces that no non-blind assignment row can be written
    without an explicit app-layer override.
    dispatched_at records when the server created the assignment.
    """

    __tablename__ = "assignment"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    golden_set_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("golden_set.id"), nullable=False
    )
    annotator_id: Mapped[str] = mapped_column(Text, nullable=False)
    blind: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    dispatched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


# ---------------------------------------------------------------------------
# M3-T08 model: label_draft (R24 append-only submit)
# ---------------------------------------------------------------------------


class LabelDraft(Base):
    """Draft annotation for the SME label form (M3-T08, R24).

    Enforces the append-only invariant at the app layer: once submitted=True
    no in-place UPDATE is permitted (the PATCH route returns 409; new
    corrections open a new round per spec §8.5).

    scope:     Token scope string ("task:{golden_set_id}:{annotator_id}").
               Plain string — no FK to golden_set so drafts can be created
               before the golden set is DB-persisted in the session.
    item_id:   Item identifier (plain string, no FK to golden_item; same reason).
    verdict:   Label verdict last written before submit (PASS / FAIL / etc.).
    reason:    Optional reasoning text.
    submitted: True after POST /label/{token}/submit; immutable thereafter.
    """

    __tablename__ = "label_draft"
    __table_args__ = (UniqueConstraint("scope", "item_id", name="uq_label_draft_scope_item"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scope: Mapped[str] = mapped_column(Text, nullable=False)
    item_id: Mapped[str] = mapped_column(Text, nullable=False)
    verdict: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))


# ---------------------------------------------------------------------------
# M3-T02 model: judge_calibration (R11)
# ---------------------------------------------------------------------------


class JudgeCalibration(Base):
    """Calibration report for a JudgeConfig fingerprint (M3-T02, R11).

    One row per calibration run.  The calibration gate (assert_scorable) checks
    whether a passing row (passed=True) exists for the current fingerprint before
    allowing a scoring Run.  A fingerprint change (model/prompt/param) produces a
    new fingerprint → no passing row → scoring blocked until recalibration passes.
    """

    __tablename__ = "judge_calibration"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    judge_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    precision: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    recall: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)


# ---------------------------------------------------------------------------
# M5-T03 model: replay_report (R17, DoD 4)
# ---------------------------------------------------------------------------


class ReplayReportRecord(Base):
    """Persisted 30-day flip-rate replay report (M5-T03, R17, DoD 4).

    Required by the approved_direction → published publish guard: the transition
    is blocked until a completed ReplayReportRecord for the version exists.
    flip_distribution stores the per-slice breakdown as a JSONB dict:
    {slice_name: {"pass_to_fail": int, "fail_to_pass": int}}.
    """

    __tablename__ = "replay_report"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    standard_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("standard_version.id"), nullable=False
    )
    window_days: Mapped[int] = mapped_column(Integer, nullable=False)
    flip_rate: Mapped[float] = mapped_column(Float, nullable=False)
    flip_distribution: Mapped[Any] = mapped_column(JSONB, nullable=False)
    interception_rate_change: Mapped[float] = mapped_column(Float, nullable=False)
    pass_to_fail_count: Mapped[int] = mapped_column(Integer, nullable=False)
    pass_to_fail_base: Mapped[int] = mapped_column(Integer, nullable=False)
    fail_to_pass_count: Mapped[int] = mapped_column(Integer, nullable=False)
    fail_to_pass_base: Mapped[int] = mapped_column(Integer, nullable=False)


# ---------------------------------------------------------------------------
# M2-T06 ORM mapper events (R6: fingerprint-change void guard)
# ---------------------------------------------------------------------------


@event.listens_for(EvidenceReceipt, "before_insert")
def _compute_evidence_receipt_hash(mapper: Any, connection: Any, target: EvidenceReceipt) -> None:  # noqa: ANN401
    """Derive and store receipt_hash before INSERT so void-guard queries work.

    Mirrors the formula in ``issue_receipt``:
    sha256(bundle_hash | fingerprint | viewer | issued_at.isoformat()).
    The issued_at Python object is identical to the one used by the caller so
    the digest matches exactly (no DB round-trip needed).
    """
    if target.bundle_hash and target.fingerprint is not None and target.viewer and target.issued_at:
        raw = (
            f"{target.bundle_hash}|{target.fingerprint}"
            f"|{target.viewer}|{target.issued_at.isoformat()}"
        )
        target.receipt_hash = hashlib.sha256(raw.encode()).hexdigest()


@event.listens_for(Approval, "before_insert")
def _reject_voided_receipt_on_approval(mapper: Any, connection: Any, target: Approval) -> None:  # noqa: ANN401
    """Raise HTTP 422 if the evidence_hash on the incoming Approval is voided.

    Runs during session.flush() before the INSERT reaches the DB.  The
    raised HTTPException propagates through flush() to the caller, so no
    call-site changes are needed (R6: fresh receipt required after fingerprint
    change; design §API surface 'fingerprint change → receipt void').
    """
    if not target.evidence_hash:
        return
    from fastapi import HTTPException  # noqa: PLC0415
    from sqlalchemy import text as _sa_text  # noqa: PLC0415

    result = connection.execute(
        _sa_text(
            "SELECT id FROM evidence_receipt"
            " WHERE receipt_hash = :rh AND voided_at IS NOT NULL LIMIT 1"
        ),
        {"rh": target.evidence_hash},
    )
    if result.fetchone() is not None:
        raise HTTPException(
            status_code=422,
            detail={
                "missing": "receipt",
                "reason": ("receipt is voided (fingerprint changed); fresh receipt required (R6)"),
            },
        )
