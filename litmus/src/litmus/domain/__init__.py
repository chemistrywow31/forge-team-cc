"""Domain entities — enums, value objects, minimal dataclasses (§3).

No I/O, no DB, no import-time side effects.
"""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass


class StandardVersionState(enum.Enum):
    """§4.1 lifecycle states for a StandardVersion."""

    draft = "draft"
    in_review = "in_review"
    approved_direction = "approved_direction"
    calibrating = "calibrating"
    baselined = "baselined"
    published = "published"
    superseded = "superseded"
    retired = "retired"


@dataclass
class StandardVersion:
    """Minimal domain entity for a versioned standard (§3)."""

    id: uuid.UUID
    state: StandardVersionState
