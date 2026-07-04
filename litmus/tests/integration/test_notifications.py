"""Integration tests — event-driven notifications (M4-T12r, RED).

TC-034 / TC-M4-26a (R26, BC6): Given an approval-arrived event fires, When fire_event
    is called with a stub transport, Then exactly one email is sent with a deep-link
    URL pointing to that single inbox item and no other.

TC-035 / TC-M4-26b (R26): Given approval items remain unresolved for >1 week (seeded
    as pending Approval rows with old created_at), When run_weekly_digest is called,
    Then at least one digest email is sent whose body references each unresolved
    item's subject_id.

RED state — collection fails with:
    ModuleNotFoundError: No module named 'litmus.api.services.notifications'
(M4-T12 creates src/litmus/api/services/notifications.py and
src/litmus/workers/digest_worker.py; this file is the RED harness.)

Requirements: R26 (§8.3 notification layer + §12 D-4), BC6 (email deep-link is
    the minimum channel and a deployment precondition — not optional).
Source: spec-delta.md §R26; plan m4f-inbox-notify.md M4-T12r.
Author: test-engineer, M4-T12r 2026-07-04.
Milestone: M4f.
"""

from __future__ import annotations

import os
import subprocess
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# RED anchor — these modules do not exist until M4-T12 creates them.
# The entire test module fails at collection time with:
#   ModuleNotFoundError: No module named 'litmus.api.services.notifications'
# ---------------------------------------------------------------------------
from litmus.api.services.notifications import (  # RED anchor  # noqa: F401
    NotificationEvent,
    fire_event,
)
from litmus.workers.digest_worker import run_weekly_digest  # RED anchor  # noqa: F401

_LITMUS_ROOT = Path(__file__).parent.parent.parent


# ---------------------------------------------------------------------------
# Stub SMTP transport — captures outbound messages; no real network call.
# BC6: email deep-link is a deployment precondition — stub lets us assert
# delivery deterministically without a live MTA.
# ---------------------------------------------------------------------------


@dataclass
class _SentEmail:
    to: str
    subject: str
    body: str


@dataclass
class _StubTransport:
    """Deterministic fake SMTP transport that captures sent emails in memory."""

    sent: list[_SentEmail] = field(default_factory=list)

    def send(self, *, to: str, subject: str, body: str) -> None:  # noqa: D401
        self.sent.append(_SentEmail(to=to, subject=subject, body=body))


# ---------------------------------------------------------------------------
# DB fixture — ephemeral PostgreSQL via testcontainers (parent conftest.py).
# Alembic upgrade head runs all existing migrations.  The m4_event migration
# will be added by M4-T12; until then TC-035 seeds via the existing approval
# table (status='pending', created_at=old_time) which already has a timestamp.
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def migrated_db_url(pg_url: str) -> str:
    """Run alembic upgrade head; return the connection URL."""
    env = {**os.environ, "DATABASE_URL": pg_url}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=_LITMUS_ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed:\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
    return pg_url


# ---------------------------------------------------------------------------
# TC-034 / TC-M4-26a — approval_arrived event → email deep-link (R26, BC6)
# Pure behavioral: no DB required — fire_event takes an event + a transport.
# ---------------------------------------------------------------------------


def test_approval_arrived_event_sends_deep_link_email() -> None:
    """Given an approval item arrives, When the approval-arrived event fires,
    Then one email is sent with a deep-link URL to that single inbox item.

    TC-034 / TC-M4-26a | R26 | spec §8.3 notification layer + §12 D-4 | M4-T12r.
    R26 MUST: 'driving at minimum an email deep-link to the specific inbox item'.
    BC6: email deep-link is a deployment precondition, not optional.
    SMTP is stubbed (deterministic, no live send).
    """
    transport = _StubTransport()
    item_id = uuid.uuid4()

    event = NotificationEvent(
        kind="approval_arrived",
        subject_id=item_id,
        recipient="reviewer@example.com",
    )
    fire_event(event=event, transport=transport)

    assert len(transport.sent) == 1, (
        f"Expected exactly 1 email for approval_arrived event; "
        f"got {len(transport.sent)} (R26 §8.3)"
    )
    email = transport.sent[0]
    deep_link = f"/inbox/{item_id}"
    assert deep_link in email.body, (
        f"Email body must contain deep-link '{deep_link}' to the specific inbox "
        f"item (R26 §8.3, BC6); body was:\n{email.body}"
    )


# ---------------------------------------------------------------------------
# TC-035 / TC-M4-26b — pending items aged >1 week → weekly digest (R26)
# Seeds two Approval rows (status='pending', created_at=2 weeks ago) using
# the existing approval table (no new table needed at RED time).
# run_weekly_digest queries for approval rows where status='pending' and
# created_at < now - 7 days, then sends one digest email referencing them.
# ---------------------------------------------------------------------------


def test_weekly_digest_sent_for_unresolved_items(migrated_db_url: str) -> None:
    """Given approval items remain unresolved for >1 week, When the digest job runs,
    Then a pending-items digest email is sent listing those unresolved items.

    TC-035 / TC-M4-26b | R26 | spec §8.3 notification layer | M4-T12r.
    R26 MUST: 'a weekly unresolved-item digest'.
    Seeds two Approval rows (status='pending', created_at=2 weeks ago) via the
    existing approval table.  SMTP is stubbed (no live send).
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from litmus.db.models import Approval

    transport = _StubTransport()
    two_weeks_ago = datetime.now(UTC) - timedelta(weeks=2)
    subject_id_a = uuid.uuid4()
    subject_id_b = uuid.uuid4()

    engine = create_engine(migrated_db_url)
    with Session(engine) as session:
        # Seed two pending approval items with old timestamps.
        # CHECK(approved_by <> produced_by) satisfied by distinct values.
        # evidence_hash=None → ORM void-guard short-circuits immediately.
        for subj, reviewer, author in [
            (subject_id_a, "reviewer-notify-a", "author-notify-a"),
            (subject_id_b, "reviewer-notify-b", "author-notify-b"),
        ]:
            session.add(
                Approval(
                    subject_id=subj,
                    approved_by=reviewer,
                    produced_by=author,
                    status="pending",
                    created_at=two_weeks_ago,
                )
            )
        session.commit()

        run_weekly_digest(
            session=session,
            recipient="admin@example.com",
            transport=transport,
        )

    assert len(transport.sent) >= 1, (
        f"Digest job must send at least one email when unresolved items exist "
        f"(R26 §8.3); got {len(transport.sent)}"
    )
    digest_body = transport.sent[0].body
    for subject_id in (subject_id_a, subject_id_b):
        assert str(subject_id) in digest_body, (
            f"Digest email body must reference unresolved item subject_id "
            f"'{subject_id}' (R26 §8.3); body was:\n{digest_body}"
        )
    engine.dispose()
