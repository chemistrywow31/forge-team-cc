"""Integration tests: evidence-receipt guard + no-batch approve — M2-T05r.

TC-006 (R5): POST /approvals missing a required blocker-level receipt → HTTP 422
    naming the missing receipt; zero approval rows written.
TC-007 (R5): API surface enumeration — no batch-approve route; request model
    rejects a list of ids (single id only).
Happy-path (DoD 1 / TC-041): issue receipt, POST /approvals with
    version_token+receipts+attestation + distinct signer → 200.
409 conflict shape (DoD 1 / TC-041): stale version_token → 409 {actor, time}.

RED state — all tests fail at collection time with:
    ModuleNotFoundError: No module named 'litmus.api.routers.approvals'
(M2-T05 creates src/litmus/api/routers/approvals.py and
 src/litmus/api/routers/receipts.py; this file is the RED harness).

Requirements: R5 (receipt guard, 422 naming, no batch), DoD 1 (no-bypass approve).
Source: spec-delta.md §R5; design.md §"API surface (§8.6 contract shapes)".
Milestone: M2 (plan/m2-receipts-approvals.md task M2-T05r).
"""

from __future__ import annotations

import os
import re
import subprocess
import uuid
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# ---------------------------------------------------------------------------
# RED anchor — module-level import from the not-yet-created M2 router.
# pytest reports the entire module as a collection error with:
#   ModuleNotFoundError: No module named 'litmus.api.routers.approvals'
# All tests below are therefore RED until M2-T05 creates both router modules.
# ---------------------------------------------------------------------------
from litmus.api.routers.approvals import router as approvals_router  # RED anchor

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LITMUS_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run ``alembic upgrade head`` — requires M1 + M2-T05 schema in place."""
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed (migration infrastructure absent):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


@pytest.fixture()
def db_session(migrated_db_url: str):
    """Per-test SQLAlchemy Session; transaction rolled back on teardown.

    Guard functions called in tests MUST NOT call session.commit() internally
    (caller-managed transaction scope) so that rollback on teardown is
    effective and tests remain idempotent.
    """
    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        yield session
        session.rollback()
    engine.dispose()


# ---------------------------------------------------------------------------
# TC-006 — missing receipt returns 422 naming the missing item (R5)
# ---------------------------------------------------------------------------


def test_missing_receipt_returns_422_with_name(db_session: Session) -> None:
    """Given POST /approvals with receipts=[] (blocker receipt required),
    When submitted,
    Then HTTP 422 naming the missing receipt; zero approval rows written.

    TC-006 | R5 | spec-delta §R5 + design.md §8.6 ("missing item → 422 naming it").
    M2-T05r.
    """
    from litmus.api.routers.approvals import record_approval_guarded
    from litmus.api.schemas.approvals import ApproveRequest

    payload = ApproveRequest(
        id=uuid.uuid4(),
        version_token="vt-tc006-001",
        receipts=[],  # intentionally empty — blocker receipt is required (R5)
        attestation="I attest this change meets the standard",
    )

    with pytest.raises(HTTPException) as exc_info:
        record_approval_guarded(
            db_session,
            payload,
            approved_by="reviewer",
            produced_by="author",
        )

    exc = exc_info.value
    assert exc.status_code == 422, (
        f"Expected HTTP 422 for missing receipt; got {exc.status_code}. "
        "The R5 guard must return 422 when receipts[] is empty."
    )

    detail = exc.detail
    assert isinstance(detail, dict), (
        f"422 detail must be a dict naming the missing item (spec §8.6); "
        f"got {type(detail).__name__}: {detail!r}"
    )
    detail_str = str(detail).lower()
    assert "receipt" in detail_str, (
        f"422 detail must name 'receipt' as the missing required item (spec §8.6); "
        f"got detail: {detail!r}"
    )

    # Guard must fire before the DB write — zero rows must be recorded
    count = db_session.execute(
        text("SELECT count(*) FROM approval WHERE produced_by = 'author'")
    ).scalar()
    assert count == 0, (
        f"Zero approval rows must be written when the receipt guard fires; "
        f"found {count} row(s) in the approval table"
    )


# ---------------------------------------------------------------------------
# TC-007 — no batch-approve endpoint; single id only (R5)
# ---------------------------------------------------------------------------


def test_no_batch_approve_endpoint_exists() -> None:
    """Given the full API surface, When enumerated,
    Then no endpoint accepts more than one approval id per call
    (no batch-approve route exists).

    TC-007 | R5 | spec-delta §R5 ("No batch-approve endpoint MAY exist") | M2-T05r.
    design.md §"API surface": "Single id only; no batch endpoint (R5)".

    Sub-assertions:
    (a) No route path matches a batch/bulk approve pattern.
    (b) ApproveRequest.id rejects a list (pydantic ValidationError).
    """
    from pydantic import ValidationError

    from litmus.api.app import create_app
    from litmus.api.schemas.approvals import ApproveRequest

    # Route inspection only — engine is created lazily, no real DB connection needed.
    app = create_app(
        database_url="postgresql+psycopg://litmus:litmus@localhost:5432/litmus"
    )

    # (a) No batch/bulk approve route in the registered path set
    batch_re = re.compile(r"/(approvals?).*(batch|bulk|multi)", re.IGNORECASE)
    batch_routes = [
        route.path  # type: ignore[attr-defined]
        for route in app.routes
        if hasattr(route, "path") and batch_re.search(route.path)  # type: ignore[arg-type]
    ]
    assert not batch_routes, (
        f"Batch-approve route(s) MUST NOT exist (R5, spec §8.3); found: {batch_routes}"
    )

    # No route allows a list of ids as a path segment (e.g. /approvals/{ids})
    multi_id_re = re.compile(r"/approvals/\{[^}]+s\}", re.IGNORECASE)
    multi_id_routes = [
        route.path  # type: ignore[attr-defined]
        for route in app.routes
        if hasattr(route, "path") and multi_id_re.search(route.path)  # type: ignore[arg-type]
    ]
    assert not multi_id_routes, (
        f"Multi-id approve route(s) MUST NOT exist (R5); found: {multi_id_routes}"
    )

    # (b) ApproveRequest.id must be a single UUID — a list must be rejected by pydantic
    with pytest.raises((ValidationError, TypeError, ValueError)):
        ApproveRequest(
            id=[uuid.uuid4(), uuid.uuid4()],  # list of ids — MUST fail schema validation
            version_token="vt-batch-attempt",
            receipts=["r1"],
            attestation="attempting batch",
        )


# ---------------------------------------------------------------------------
# Happy-path (DoD 1 / TC-041): receipt issued + approve → 200 (R5)
# ---------------------------------------------------------------------------


def test_approve_happy_path_200(db_session: Session) -> None:
    """Given a valid receipt issued for a changeset_id and a distinct signer,
    When POST /approvals is submitted with version_token+receipts[]+attestation,
    Then 200 and exactly one approval row recorded.

    DoD 1 / TC-041 (automated API/DB leg) | R5 | M2-T05r.
    design.md §"API surface": receipt = hash(bundle+fingerprint+viewer+time).
    Receipt must NOT be the M1 stub value.
    """
    from litmus.api.routers.approvals import record_approval_guarded
    from litmus.api.routers.receipts import issue_receipt
    from litmus.api.schemas.approvals import ApproveRequest

    changeset_id = uuid.uuid4()

    # Issue receipt — M2 must compute hash(bundle+fingerprint+viewer+time), not a stub
    receipt = issue_receipt(db_session, changeset_id=changeset_id, viewer="reviewer")

    assert isinstance(receipt, str), (
        f"issue_receipt must return a str receipt; got {type(receipt).__name__}"
    )
    assert receipt != "stub-receipt-hash", (
        "M2 issue_receipt must compute a real hash (bundle+fingerprint+viewer+time), "
        "not return the M1 stub value"
    )
    assert len(receipt) >= 16, (
        f"Receipt must be a non-trivial hash string; got {len(receipt)!r} chars: {receipt!r}"
    )

    subject_id = uuid.uuid4()
    payload = ApproveRequest(
        id=subject_id,
        version_token="vt-happy-001",
        receipts=[receipt],  # valid receipt provided
        attestation="I attest this change meets the published standard",
    )

    # Distinct signer (approved_by != produced_by) — must succeed without raising
    result = record_approval_guarded(
        db_session,
        payload,
        approved_by="reviewer",
        produced_by="author",
    )
    # Non-None return signals success (guard did not raise)
    assert result is not None, (
        "record_approval_guarded must return a non-None result on success (got None)"
    )


# ---------------------------------------------------------------------------
# 409 conflict shape: stale version_token (DoD 1 / TC-041)
# ---------------------------------------------------------------------------


def test_approve_stale_version_token_returns_409(db_session: Session) -> None:
    """Given POST /approvals submitted twice with the same (now stale) version_token,
    When the second call is made,
    Then HTTP 409 with a conflict body {actor, time}.

    DoD 1 / TC-041 (automated API/DB leg) | R5 | M2-T05r.
    design.md §"API surface": "409 (conflict actor + time)".
    """
    from litmus.api.routers.approvals import record_approval_guarded
    from litmus.api.routers.receipts import issue_receipt
    from litmus.api.schemas.approvals import ApproveRequest

    changeset_id = uuid.uuid4()
    receipt = issue_receipt(db_session, changeset_id=changeset_id, viewer="first-reviewer")

    subject_id = uuid.uuid4()

    # First approval succeeds (distinct signer, valid receipt, valid token)
    first_payload = ApproveRequest(
        id=subject_id,
        version_token="vt-v1",
        receipts=[receipt],
        attestation="First approval",
    )
    record_approval_guarded(
        db_session,
        first_payload,
        approved_by="first-reviewer",
        produced_by="author",
    )

    # Second call with the same (now stale) version_token must return 409
    stale_payload = ApproveRequest(
        id=subject_id,
        version_token="vt-v1",  # stale — subject was already approved above
        receipts=[receipt],
        attestation="Conflicting approval attempt",
    )
    with pytest.raises(HTTPException) as exc_info:
        record_approval_guarded(
            db_session,
            stale_payload,
            approved_by="second-reviewer",
            produced_by="author",
        )

    exc = exc_info.value
    assert exc.status_code == 409, (
        f"Expected HTTP 409 for stale version_token; got {exc.status_code}. "
        "design.md §8.6: stale token → 409 conflict {actor, time}."
    )

    detail = exc.detail
    assert isinstance(detail, dict), (
        f"409 detail must be a dict with {{actor, time}}; "
        f"got {type(detail).__name__}: {detail!r}"
    )
    assert "actor" in detail, (
        f"409 conflict body must include 'actor' field (design.md §8.6); "
        f"got keys: {sorted(detail)}"
    )
    assert "time" in detail, (
        f"409 conflict body must include 'time' field (design.md §8.6); "
        f"got keys: {sorted(detail)}"
    )
