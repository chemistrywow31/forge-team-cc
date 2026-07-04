"""Weekly digest worker: unresolved-item pending digest (M4-T12, R26).

R26 (§8.3 notification layer): a weekly unresolved-item digest.
Selects Approval rows where status='pending' and created_at < now - 7 days,
then sends one digest email listing all unresolved items by subject_id.

SMTP is behind a transport interface so tests inject a stub (no live send).
Design: BC5/BC8 (single-VM Compose worker); mirrors canary_worker.py pattern.

Public API
----------
run_weekly_digest(*, session, recipient, transport) -> None
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from litmus.db.models import Approval

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Transport protocol
# ---------------------------------------------------------------------------


class EmailTransport(Protocol):
    """Minimal SMTP transport interface (BC6: email is the minimum channel)."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        """Send one email message."""
        ...


# ---------------------------------------------------------------------------
# run_weekly_digest
# ---------------------------------------------------------------------------


def run_weekly_digest(
    *,
    session: Session,
    recipient: str,
    transport: EmailTransport,
) -> None:
    """Send a weekly digest of unresolved pending approval items (R26).

    Queries Approval rows where status='pending' and
    created_at < now(UTC) - 7 days.  Sends one digest email whose body
    references each unresolved item's subject_id.  No email is sent when
    no unresolved items exist.

    Args:
        session:   Active SQLAlchemy session (caller manages transaction).
        recipient: Email address of the digest recipient.
        transport: Email transport (injected; stub in tests — no live send).
    """
    cutoff = datetime.now(UTC) - timedelta(weeks=1)
    stmt = select(Approval).where(
        Approval.status == "pending",
        Approval.created_at < cutoff,
    )
    rows = list(session.scalars(stmt))

    if not rows:
        logger.info("digest_worker: no unresolved items; skipping digest")
        return

    item_lines = "\n".join(
        f"- {row.subject_id}  (/inbox/{row.subject_id})" for row in rows
    )
    body = (
        f"Weekly unresolved items digest ({len(rows)} items pending >1 week):\n\n"
        f"{item_lines}"
    )
    transport.send(
        to=recipient,
        subject=f"Litmus weekly digest: {len(rows)} unresolved items",
        body=body,
    )
    logger.info("digest_worker: sent digest for %d unresolved items", len(rows))
