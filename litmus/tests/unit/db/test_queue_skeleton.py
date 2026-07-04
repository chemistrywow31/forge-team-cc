"""Structural unit tests for db/queue.py (M1-T08 skeleton).

Verifies:
- enqueue(session, run_id) -> uuid.UUID signature is present and typed.
- dequeue(session, worker_id) -> TaskQueue | None signature is present and typed.
- _DEQUEUE_STMT compiled with the PostgreSQL dialect emits FOR UPDATE SKIP LOCKED.

No real database connection is required — pure structural inspection.
Requirement: M1-T08 (roadmap §M1 / §6 Q1 skeleton, design.md §"Data model — DDL sketch").
"""

from __future__ import annotations

import inspect
import typing
import uuid

from sqlalchemy.dialects import postgresql

from litmus.db import queue
from litmus.db.models import TaskQueue


def test_enqueue_callable_with_typed_signature() -> None:
    """enqueue must be callable, accept (session, run_id), and return uuid.UUID."""
    assert callable(queue.enqueue), "queue.enqueue must be callable"
    sig = inspect.signature(queue.enqueue)
    params = list(sig.parameters.keys())
    assert "session" in params, f"enqueue must have 'session' param; got {params}"
    assert "run_id" in params, f"enqueue must have 'run_id' param; got {params}"
    # get_type_hints evaluates string annotations (from __future__ import annotations)
    hints = typing.get_type_hints(queue.enqueue)
    assert hints.get("return") is uuid.UUID, (
        f"enqueue return annotation must be uuid.UUID, got {hints.get('return')!r}"
    )


def test_dequeue_callable_with_typed_signature() -> None:
    """dequeue must be callable, accept (session, worker_id), and declare TaskQueue | None."""
    assert callable(queue.dequeue), "queue.dequeue must be callable"
    sig = inspect.signature(queue.dequeue)
    params = list(sig.parameters.keys())
    assert "session" in params, f"dequeue must have 'session' param; got {params}"
    assert "worker_id" in params, f"dequeue must have 'worker_id' param; got {params}"
    hints = typing.get_type_hints(queue.dequeue)
    assert "return" in hints, "dequeue must have a return type annotation"
    # Return type must include TaskQueue (the ORM row for task_queue)
    return_args = typing.get_args(hints["return"])
    assert TaskQueue in return_args, (
        f"dequeue return type must include TaskQueue; got {hints['return']!r}"
    )


def test_dequeue_stmt_sql_contains_for_update_skip_locked() -> None:
    """_DEQUEUE_STMT compiled with PostgreSQL dialect must contain FOR UPDATE SKIP LOCKED."""
    compiled = queue._DEQUEUE_STMT.compile(dialect=postgresql.dialect())
    sql_text = str(compiled).upper()
    assert "FOR UPDATE SKIP LOCKED" in sql_text, (
        f"Expected 'FOR UPDATE SKIP LOCKED' in compiled SQL. Got:\n{sql_text}"
    )
