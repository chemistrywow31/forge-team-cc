"""Canary worker: weekly-schedulable drift detection entry (M4-T08, R15).

Provides run_canary_job() for invoking the canary check within its own
transaction.  No live cron in tests — the function is invoked directly.

Design: BC5/BC8 (single-VM Compose worker); mirrors runner_worker.py pattern.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Session

from litmus.api.services.canary import run_canary

logger = logging.getLogger(__name__)


def run_canary_job(
    engine: sa.Engine,
    current_fingerprint: str,
    baseline_fingerprint: str,
    baseline_id: str,
) -> dict[str, Any]:
    """Execute one canary drift check in its own transaction.

    Wraps run_canary in a session+begin block so the caller does not need
    to manage the transaction.  Returns a summary dict suitable for logging
    or scheduling frameworks.

    Args:
        engine:               SQLAlchemy engine connected to the DB.
        current_fingerprint:  Observed provider fingerprint this cycle.
        baseline_fingerprint: Expected fingerprint from the Baseline record.
        baseline_id:          UUID string of the Baseline to regress against.

    Returns:
        Dict with 'drift' bool and 'changeset_id' str-or-None.
    """
    with Session(engine) as session:
        with session.begin():
            result = run_canary(
                session,
                current_fingerprint=current_fingerprint,
                baseline_fingerprint=baseline_fingerprint,
                baseline_id=baseline_id,
            )
    logger.info(
        "canary_worker: drift=%s changeset_id=%s",
        result.drift,
        result.changeset_id,
    )
    return {
        "drift": result.drift,
        "changeset_id": str(result.changeset_id) if result.changeset_id else None,
    }


if __name__ == "__main__":  # pragma: no cover
    import sys

    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    _db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://litmus:changeme@postgres:5432/litmus",
    )
    _current_fp = os.environ.get("CANARY_CURRENT_FINGERPRINT", "")
    _baseline_fp = os.environ.get("CANARY_BASELINE_FINGERPRINT", "")
    _baseline_id = os.environ.get("CANARY_BASELINE_ID", "")

    if not all([_current_fp, _baseline_fp, _baseline_id]):
        logger.error(
            "CANARY_CURRENT_FINGERPRINT, CANARY_BASELINE_FINGERPRINT, "
            "and CANARY_BASELINE_ID must be set"
        )
        sys.exit(1)

    _engine = sa.create_engine(_db_url)
    _summary = run_canary_job(_engine, _current_fp, _baseline_fp, _baseline_id)
    logger.info("canary result: %s", _summary)
