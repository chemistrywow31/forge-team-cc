"""Runner worker — task_queue drain loop.

drain_once() claims one pending task_queue row via FOR UPDATE SKIP LOCKED,
executes the Run through the M2-T03 runner core, persists results, and marks
the queue row completed.  All work is committed in a single transaction so the
SKIP LOCKED row-lock covers the entire execution window.

The infinite drain loop runs only under __main__ (BC5 single-VM Docker
Compose worker).  Tests drive drain_once() directly.

Design: BC1 (FOR UPDATE SKIP LOCKED) + BC5/BC8 (single-VM Compose worker).
"""

from __future__ import annotations

import logging
import os
import time
import uuid

import sqlalchemy as sa
from sqlalchemy.orm import Session

from litmus.db.queue import claim_next, mark_done, mark_failed
from litmus.runner.runner import execute_run

logger = logging.getLogger(__name__)

_POLL_INTERVAL_S: float = float(os.environ.get("WORKER_POLL_INTERVAL", "5"))


def drain_once(engine: sa.Engine, worker_id: str = "worker") -> bool:
    """Claim one pending task_queue row and execute the run.

    Returns True if a row was processed, False if the queue was empty.
    Owns its own session and commit; holds the SKIP LOCKED row lock for the
    full duration of execute_run (single atomic transaction).

    Args:
        engine: SQLAlchemy engine connected to the Postgres instance.
        worker_id: Identifier stamped onto the task_queue row as locked_by.
    """
    with Session(engine) as session:
        with session.begin():
            tq_row = claim_next(session, worker_id)
            if tq_row is None:
                return False

            tq_id: uuid.UUID = tq_row.id
            run_id: uuid.UUID = tq_row.run_id  # type: ignore[assignment]

            # M2: golden_item table arrives in M3; pass one synthetic item so
            # execute_run produces at least one run_result and advances
            # run.status to 'completed'.
            items: list[dict[str, object]] = [
                {"id": uuid.uuid4(), "prompt": "synthetic"}
            ]

            try:
                execute_run(session, run_id, items=items)
                mark_done(session, tq_id)
                logger.info(
                    "drain_once: run=%s completed by worker=%s", run_id, worker_id
                )
            except Exception:
                mark_failed(session, tq_id)
                logger.exception("drain_once: run=%s failed", run_id)
                raise
        # session.begin().__exit__ commits on success, rolls back on exception

    return True


def _drain_loop(engine: sa.Engine, worker_id: str) -> None:
    """Infinite drain loop; polls every _POLL_INTERVAL_S seconds when idle."""
    logger.info("runner_worker starting; worker_id=%s", worker_id)
    while True:
        processed = drain_once(engine, worker_id)
        if not processed:
            time.sleep(_POLL_INTERVAL_S)


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    _db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://litmus:changeme@postgres:5432/litmus",
    )
    _engine = sa.create_engine(_db_url)
    _worker_id = os.environ.get("WORKER_ID", "runner-worker-0")
    _drain_loop(_engine, _worker_id)
