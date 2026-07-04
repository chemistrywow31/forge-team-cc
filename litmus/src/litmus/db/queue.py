"""Queue helper: enqueue / dequeue against task_queue (M1 skeleton).

dequeue builds SELECT … FROM task_queue WHERE status = 'pending'
FOR UPDATE SKIP LOCKED LIMIT 1 (PostgreSQL SKIP LOCKED advisory locking).
The full runner invocation (claim-loop body) is completed in M2.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Session

from litmus.db.models import TaskQueue

# Claim statement: SELECT … WHERE status='pending' FOR UPDATE SKIP LOCKED LIMIT 1.
# Exposed as a module constant so tests/unit/db/test_queue_skeleton.py can
# verify the compiled SQL without a live database connection (M1 skeleton).
_DEQUEUE_STMT = (
    sa.select(TaskQueue)
    .where(TaskQueue.status == "pending")
    .with_for_update(skip_locked=True)
    .limit(1)
)


def enqueue(session: Session, run_id: uuid.UUID) -> uuid.UUID:
    """Insert a pending task_queue row and return its newly-assigned id."""
    row = TaskQueue(id=uuid.uuid4(), run_id=run_id, status="pending")
    session.add(row)
    session.flush()
    return row.id


def dequeue(session: Session, worker_id: str) -> TaskQueue | None:
    """Claim the next pending task using SELECT … FOR UPDATE SKIP LOCKED.

    Executes the SKIP LOCKED claim, sets locked_by / locked_at on the row,
    and returns the locked TaskQueue row.  Returns None when the queue is
    empty.  The runner invocation (claim-loop body) is completed in M2.
    """
    row: TaskQueue | None = session.scalars(_DEQUEUE_STMT).first()
    if row is None:
        return None
    row.locked_by = worker_id
    row.locked_at = datetime.now(tz=UTC)
    session.flush()
    return row


def claim_next(session: Session, worker_id: str) -> TaskQueue | None:
    """Claim the next pending task, setting status='claimed' + lock metadata.

    Wraps the SKIP LOCKED statement, marks the row as claimed, and returns
    it.  Returns None when the queue is empty.  Caller owns commit/rollback.
    """
    row: TaskQueue | None = session.scalars(_DEQUEUE_STMT).first()
    if row is None:
        return None
    row.status = "claimed"
    row.locked_by = worker_id
    row.locked_at = datetime.now(tz=UTC)
    session.flush()
    return row


def mark_done(session: Session, tq_id: uuid.UUID) -> None:
    """Mark a task_queue row as completed (idempotent, transactional)."""
    row: TaskQueue | None = session.get(TaskQueue, tq_id)
    if row is not None and row.status != "completed":
        row.status = "completed"
        session.flush()


def mark_failed(session: Session, tq_id: uuid.UUID, reason: str = "") -> None:
    """Mark a task_queue row as failed (idempotent, transactional)."""
    row: TaskQueue | None = session.get(TaskQueue, tq_id)
    if row is not None and row.status != "failed":
        row.status = "failed"
        session.flush()
