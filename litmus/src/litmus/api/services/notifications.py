"""Notification service: event-driven email deep-link (M4-T12, R26, BC6).

R26 (§8.3 notification layer + §12 D-4): on approval-arrived/replay-ready/
cooldown-expired/sla-overdue events, drive at minimum an email deep-link to
the specific inbox item.  BC6: email deep-link is a deployment precondition,
not optional.

SMTP is behind a transport interface so tests inject a stub (no live send).

Public API
----------
NotificationEvent  dataclass(kind, subject_id, recipient)
fire_event(*, event, transport) -> None
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol

# ---------------------------------------------------------------------------
# Transport protocol — injected by callers; tests use _StubTransport.
# ---------------------------------------------------------------------------


class EmailTransport(Protocol):
    """Minimal SMTP transport interface (BC6: email is the minimum channel)."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        """Send one email message.

        Args:
            to:      Recipient email address.
            subject: Email subject line.
            body:    Plain-text email body.
        """
        ...


# ---------------------------------------------------------------------------
# Event dataclass
# ---------------------------------------------------------------------------


@dataclass
class NotificationEvent:
    """An event that triggers a notification email (R26).

    Attributes:
        kind:       Event kind — one of approval_arrived, replay_ready,
                    cooldown_expired, sla_overdue (R26 §8.3).
        subject_id: UUID of the inbox item this event refers to.
        recipient:  Email address of the notification recipient.
    """

    kind: str
    subject_id: uuid.UUID
    recipient: str


# ---------------------------------------------------------------------------
# fire_event
# ---------------------------------------------------------------------------

_SUBJECTS: dict[str, str] = {
    "approval_arrived": "Action required: approval item arrived",
    "replay_ready": "Replay report ready for review",
    "cooldown_expired": "Cooldown period expired — action available",
    "sla_overdue": "SLA overdue: review required",
}


def fire_event(*, event: NotificationEvent, transport: EmailTransport) -> None:
    """Send a notification email for the given event (R26, BC6).

    R26 MUST: 'driving at minimum an email deep-link to the specific inbox
    item'.  BC6: email deep-link is a deployment precondition, not optional.
    Exactly one email is sent per fire_event call.

    Args:
        event:     The notification event to fire.
        transport: Email transport (injected; stub in tests — no live send).
    """
    deep_link = f"/inbox/{event.subject_id}"
    subject = _SUBJECTS.get(event.kind, f"Litmus notification: {event.kind}")
    body = f"{subject}\n\nReview this item: {deep_link}"
    transport.send(to=event.recipient, subject=subject, body=body)
