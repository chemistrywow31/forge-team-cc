"""Actor identity — kind and role (R7, §2.1 / §4.1).

Pure-domain value objects; no I/O, no DB dependency.
The ActorKind is a SYSTEM-SUPPLIED datum (from the auth/API layer);
it is never a caller-declared boolean flag.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass


class ActorKind(enum.Enum):
    """The provenance class of the actor making a request."""

    human = "human"
    ai = "ai"
    service = "service"


class Role(enum.Enum):
    """Organisational role of the actor within a StandardVersion workflow."""

    owner = "owner"
    reviewer = "reviewer"
    sme = "sme"


@dataclass(frozen=True)
class Actor:
    """Immutable actor identity value object.

    Both fields are required; the caller (API/CLI auth layer) supplies them.
    There is no ``bypass`` or ``approved`` field — the state machine decides
    acceptance based on these system-supplied values alone (R7).
    """

    kind: ActorKind
    role: Role
