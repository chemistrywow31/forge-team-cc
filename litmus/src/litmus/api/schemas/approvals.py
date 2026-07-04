"""Pydantic schemas for the M2 approval + receipt guard (R5, DoD 1).

Shapes
------
ApproveRequest      POST /approvals payload — single id; forbids batch by type.
ReceiptView         POST /evidence/receipts response.
ConflictResponse    409 body: stale version_token.

Source: spec-delta.md §R5; design.md §"API surface (§8.6 contract shapes)".
Milestone: M2-T05 (m2-receipts-approvals.md).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class ApproveRequest(BaseModel):
    """§8.6 POST /approvals payload (M2 receipt guard).

    ``id`` is typed as ``uuid.UUID`` — a single value — so pydantic rejects a
    list at validation time, structurally preventing batch approval (R5/TC-007).
    """

    id: uuid.UUID
    version_token: str
    receipts: list[str]
    attestation: str


class ReceiptView(BaseModel):
    """POST /evidence/receipts response — the issued receipt hash."""

    receipt: str


class ConflictResponse(BaseModel):
    """§8.6 409 conflict response body: stale version_token."""

    actor: str
    time: datetime
