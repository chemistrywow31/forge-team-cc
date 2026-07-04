"""RED integration tests for the runner core — M2-T03r.

Asserts the observable run-execution contract:
  (a) execute_run() over N items persists exactly N run_result rows, each with
      a non-None cost and latency.
  (b) run.fingerprint is stamped with the M2-T01 fingerprint of the target config.
  (c) A provider error on one item produces a recorded partial-failure run_result
      row, not an unhandled exception.

These tests FAIL until M2-T03 implements:
    src/litmus/runner/runner.py
    src/litmus/runner/adapters/ (base, anthropic, openai_compat)
    src/litmus/runner/fingerprint.py  (M2-T01 — assumed present at M1 exit)

Correct failure reason (RED state):
    ModuleNotFoundError: No module named 'litmus.runner'

Ephemeral Postgres 16 (testcontainers, session-scoped); tables created via
Base.metadata.create_all so this file does not depend on alembic being complete.
Per-test session is rolled back on teardown — no state leaks between tests.

M2 infra guard (no owned R); no test-cases.md row is added per plan/m2-runner-adapters.md.
Milestone: M2 (plan/m2-runner-adapters.md task M2-T03r steps 2–3).
"""

from __future__ import annotations

import uuid
from collections.abc import Generator
from decimal import Decimal
from types import SimpleNamespace

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

from litmus.db.models import Base, Run, RunResult  # M1 models — present at M1 exit
from litmus.runner.fingerprint import fingerprint  # RED: ModuleNotFoundError
from litmus.runner.runner import execute_run  # RED: ModuleNotFoundError

# ---------------------------------------------------------------------------
# Canonical config components — mirrors test_fingerprint.py BASE_COMPONENTS
# ---------------------------------------------------------------------------

_BASE_COMPONENTS: dict[str, object] = {
    "prompt": "You are a judge. Evaluate the following response carefully.",
    "model_id": "claude-3-opus-20240229",
    "model_version": "2024-02-29",
    "params": {"temperature": 0.0, "max_tokens": 256},
    "rubric_version": "v1.0.0",
    "dataset_version": "golden-v2",
    "judge_fingerprint": "abc123def456cafe",
}

_EXPECTED_FINGERPRINT: str = fingerprint(_BASE_COMPONENTS)  # evaluated at import time

# ---------------------------------------------------------------------------
# Three synthetic items the runner will process (id + prompt per item)
# ---------------------------------------------------------------------------

_ITEMS: list[dict[str, object]] = [
    {"id": uuid.UUID("aaaaaaaa-0001-0001-0001-aaaaaaaaaaaa"), "prompt": "Evaluate item 1."},
    {"id": uuid.UUID("aaaaaaaa-0002-0002-0002-aaaaaaaaaaaa"), "prompt": "Evaluate item 2."},
    {"id": uuid.UUID("aaaaaaaa-0003-0003-0003-aaaaaaaaaaaa"), "prompt": "Evaluate item 3."},
]

# ---------------------------------------------------------------------------
# Fake NormalizedResult returned by the mock adapter (success path)
# ---------------------------------------------------------------------------

_FAKE_RESULT = SimpleNamespace(
    text="stubbed verdict text",
    tokens_in=10,
    tokens_out=5,
    cost=Decimal("0.0025"),
    latency_ms=123.4,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def db_engine(pg_url: str) -> Generator[sa.Engine, None, None]:
    """Engine pointing at the ephemeral PG instance with all M1 tables created."""
    engine = sa.create_engine(pg_url)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine: sa.Engine) -> Generator[Session, None, None]:
    """Per-test transactional session — rolled back on teardown (clean slate)."""
    with Session(db_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def seeded_run(db_session: Session) -> uuid.UUID:
    """Insert a pending Run row and return its id.

    The run starts with no fingerprint (the runner stamps it).
    """
    run = Run(
        id=uuid.uuid4(),
        fingerprint=None,
        status="pending",
        cost_so_far=Decimal("0"),
    )
    db_session.add(run)
    db_session.flush()
    return run.id


# ---------------------------------------------------------------------------
# Mock adapter factory used by all three tests
# ---------------------------------------------------------------------------


class _MockSuccessAdapter:
    """Returns _FAKE_RESULT for every item; no provider call."""

    def complete(self, prompt: str, params: dict[str, object]) -> object:
        return _FAKE_RESULT


class _MockPartialFailureAdapter:
    """Raises RuntimeError on the second item; succeeds on all others."""

    _call: int = 0

    def complete(self, prompt: str, params: dict[str, object]) -> object:
        self._call += 1
        if self._call == 2:
            raise RuntimeError("stubbed provider error on item 2")
        return _FAKE_RESULT


# ---------------------------------------------------------------------------
# Test 1 — N=3 items → 3 run_result rows with cost + latency
# ---------------------------------------------------------------------------


def test_execute_run_persists_run_result_per_item(
    db_session: Session,
    seeded_run: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given a Run seeded in the DB and 3 items,
    When execute_run() is called with a mocked success adapter,
    Then exactly 3 run_result rows are persisted, each with a non-None cost
    and non-None latency.

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 2.
    """
    monkeypatch.setattr(
        "litmus.runner.runner.AnthropicAdapter",
        lambda **kwargs: _MockSuccessAdapter(),
    )

    execute_run(db_session, seeded_run, _ITEMS)

    results = (
        db_session.execute(
            sa.select(RunResult).where(RunResult.run_id == seeded_run)
        )
        .scalars()
        .all()
    )

    assert len(results) == 3, (
        f"Expected 3 run_result rows for {len(_ITEMS)} items, got {len(results)}"
    )
    for row in results:
        assert row.cost is not None, "run_result.cost must be persisted (not None)"
        assert row.latency is not None, "run_result.latency must be persisted (not None)"


# ---------------------------------------------------------------------------
# Test 2 — run.fingerprint is stamped with the M2-T01 fingerprint value
# ---------------------------------------------------------------------------


def test_execute_run_stamps_run_fingerprint(
    db_session: Session,
    seeded_run: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given a pending Run with no fingerprint and a target config whose components
    match _BASE_COMPONENTS, When execute_run() completes,
    Then run.fingerprint equals the M2-T01 fingerprint of those components.

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 2.
    """
    monkeypatch.setattr(
        "litmus.runner.runner.AnthropicAdapter",
        lambda **kwargs: _MockSuccessAdapter(),
    )

    execute_run(db_session, seeded_run, _ITEMS, config_components=_BASE_COMPONENTS)

    run_row = db_session.get(Run, seeded_run)
    assert run_row is not None
    assert run_row.fingerprint == _EXPECTED_FINGERPRINT, (
        f"run.fingerprint={run_row.fingerprint!r} != "
        f"expected M2-T01 fingerprint {_EXPECTED_FINGERPRINT!r}"
    )


# ---------------------------------------------------------------------------
# Test 3 — provider error on one item → partial-failure result, not a crash
# ---------------------------------------------------------------------------


def test_provider_error_on_one_item_yields_partial_failure_result(
    db_session: Session,
    seeded_run: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given a Run with 3 items and an adapter that raises RuntimeError on item 2,
    When execute_run() is called,
    Then no exception propagates to the caller AND a run_result row for item 2 is
    persisted with a non-None verdict indicating failure (not a silent skip).

    M2 infra guard | plan/m2-runner-adapters.md M2-T03r step 3.
    """
    adapter = _MockPartialFailureAdapter()
    monkeypatch.setattr(
        "litmus.runner.runner.AnthropicAdapter",
        lambda **kwargs: adapter,
    )

    # Must not raise
    execute_run(db_session, seeded_run, _ITEMS)

    results = (
        db_session.execute(
            sa.select(RunResult).where(RunResult.run_id == seeded_run)
        )
        .scalars()
        .all()
    )

    assert len(results) == 3, (
        f"All 3 items must produce a run_result row (partial failure must be recorded, "
        f"not dropped); got {len(results)}"
    )

    # The second item's result must signal failure
    failed_item_id = _ITEMS[1]["id"]
    failed_row = next(
        (r for r in results if r.item_id == failed_item_id), None
    )
    assert failed_row is not None, f"No run_result row found for failed item {failed_item_id}"
    assert failed_row.verdict is not None, (
        "Partial-failure run_result.verdict must be set (e.g. 'error'), not None"
    )
