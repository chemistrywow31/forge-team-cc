"""RED integration tests — task_queue SKIP LOCKED + worker drain — M2-T04r.

Observable behaviors asserted:
  (a) Two concurrent consumers claiming via FOR UPDATE SKIP LOCKED never lock the same row.
  (b) Worker drain_once drives a queued Run to 'completed'; run has run_result rows.

Correct failure reason (RED):
    ModuleNotFoundError: No module named 'litmus.workers'
    (drain_once import at module level causes the entire file to fail)

M2 infra guard (no owned R); no test-cases.md rows added per plan/m2-runner-adapters.md.
Milestone: M2 (plan/m2-runner-adapters.md task M2-T04r steps 1-2).
"""

from __future__ import annotations

import uuid
from collections.abc import Generator
from decimal import Decimal
from types import SimpleNamespace

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import Session

from litmus.db.models import Base, Run, RunResult, TaskQueue
from litmus.db.queue import enqueue  # present since M1 exit
from litmus.workers.runner_worker import drain_once  # RED: ModuleNotFoundError

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def db_engine(pg_url: str) -> Generator[sa.Engine, None, None]:
    """Engine with all M1 tables created against the ephemeral Postgres container."""
    engine = sa.create_engine(pg_url)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def _insert_pending_run(session: Session) -> uuid.UUID:
    """Helper: insert one pending Run, flush, return its id."""
    run = Run(
        id=uuid.uuid4(),
        fingerprint=None,
        status="pending",
        cost_so_far=Decimal("0"),
    )
    session.add(run)
    session.flush()
    return run.id


# ---------------------------------------------------------------------------
# Test 1 — Concurrent SKIP LOCKED claims must target distinct rows (no overlap)
# ---------------------------------------------------------------------------


def test_concurrent_claims_never_overlap(db_engine: sa.Engine) -> None:
    """Given 2 pending task_queue rows,
    When two concurrent sessions each run FOR UPDATE SKIP LOCKED LIMIT 1,
    Then each session claims a distinct row — no double-dispatch.

    M2 infra guard | plan/m2-runner-adapters.md M2-T04r step 1.
    """
    # Seed two pending runs + queue rows in a committed transaction
    with Session(db_engine) as seed:
        run_id_a = _insert_pending_run(seed)
        run_id_b = _insert_pending_run(seed)
        seed.add_all([
            TaskQueue(id=uuid.uuid4(), run_id=run_id_a, status="pending"),
            TaskQueue(id=uuid.uuid4(), run_id=run_id_b, status="pending"),
        ])
        seed.commit()

    skip_locked_stmt = (
        sa.select(TaskQueue)
        .where(TaskQueue.status == "pending")
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    # Two independent connections; each begins its own transaction.
    with db_engine.connect() as conn1, db_engine.connect() as conn2:
        txn1 = conn1.begin()
        txn2 = conn2.begin()
        try:
            # conn1 claims first — acquires row-level lock on the chosen row
            row_a = conn1.execute(skip_locked_stmt).mappings().first()
            # conn2 SKIP LOCKED — skips the row locked by conn1, claims the other
            row_b = conn2.execute(skip_locked_stmt).mappings().first()

            assert row_a is not None, "first session must claim a pending row"
            assert row_b is not None, "second session must claim a pending row"
            assert row_a["id"] != row_b["id"], (
                f"FOR UPDATE SKIP LOCKED must prevent double-dispatch; "
                f"both sessions claimed id={row_a['id']}"
            )
        finally:
            txn1.rollback()
            txn2.rollback()

    # Cleanup seeded data (not rolled back by the test itself)
    with Session(db_engine) as cleanup:
        cleanup.execute(
            sa.delete(TaskQueue).where(
                TaskQueue.run_id.in_([run_id_a, run_id_b])
            )
        )
        cleanup.execute(
            sa.delete(Run).where(Run.id.in_([run_id_a, run_id_b]))
        )
        cleanup.commit()


# ---------------------------------------------------------------------------
# Test 2 — drain_once drives a queued Run to completed; run_result rows exist
# ---------------------------------------------------------------------------

_FAKE_RESULT = SimpleNamespace(
    text="stubbed verdict text",
    tokens_in=8,
    tokens_out=4,
    cost=Decimal("0.001"),
    latency_ms=50.0,
)


def test_drain_once_completes_queued_run(
    db_engine: sa.Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Given one pending task_queue row pointing to a pending Run,
    When drain_once() is called (runner adapter mocked, no real provider call),
    Then the task_queue row reaches status='completed' and the Run has ≥1 run_result row.

    M2 infra guard | plan/m2-runner-adapters.md M2-T04r step 2.
    """
    # Seed one pending Run + enqueue it
    with Session(db_engine) as seed:
        run_id = _insert_pending_run(seed)
        seed.commit()  # flush Run before enqueue so FK resolves
        tq_id = enqueue(seed, run_id)
        seed.commit()

    # Mock the provider adapter so no real network call occurs
    monkeypatch.setattr(
        "litmus.runner.runner.AnthropicAdapter",
        lambda **kwargs: SimpleNamespace(
            complete=lambda prompt, params: _FAKE_RESULT
        ),
    )

    # drain_once owns its own DB session and commit
    drain_once(db_engine, worker_id="test-worker-m2t04r")

    # Observable assertions: queue row completed + run advanced
    with Session(db_engine) as verify:
        tq_row = verify.get(TaskQueue, tq_id)
        assert tq_row is not None
        assert tq_row.status == "completed", (
            f"task_queue row must reach 'completed' after drain_once; "
            f"got status={tq_row.status!r}"
        )

        run_row = verify.get(Run, run_id)
        assert run_row is not None
        assert run_row.status == "completed", (
            f"Run.status must be 'completed' after drain_once; got {run_row.status!r}"
        )

        result_rows = verify.scalars(
            sa.select(RunResult).where(RunResult.run_id == run_id)
        ).all()
        assert len(result_rows) >= 1, (
            "At least one run_result row must exist after drain_once executed the run"
        )

    # Cleanup committed data
    with Session(db_engine) as cleanup:
        cleanup.execute(sa.delete(RunResult).where(RunResult.run_id == run_id))
        cleanup.execute(sa.delete(TaskQueue).where(TaskQueue.id == tq_id))
        cleanup.execute(sa.delete(Run).where(Run.id == run_id))
        cleanup.commit()
