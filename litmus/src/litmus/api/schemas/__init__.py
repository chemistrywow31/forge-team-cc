"""Pydantic request/response schemas — §8.6 API contract shapes (M1 scaffold).

Shapes defined here:
  ApprovalRequest     POST /approvals payload
  ReceiptRequest      POST /evidence/receipts payload
  ReceiptResponse     POST /evidence/receipts response
  RunProgress         GET /runs/{id}/progress response
  ListParams          pagination/filter/sort params (same payload CLI + Web, R21)
  CrossFingerprintRefusal  cross-fingerprint compare refusal (R19)
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class ApprovalRequest(BaseModel):
    """§8.6 POST /approvals payload.

    M1 scaffold: ``approved_by`` and ``produced_by`` are explicit request fields
    because auth middleware lands in M2.  The R1 same-person CHECK is enforced
    by ``record_approval`` which maps IntegrityError → HTTP 422.
    """

    id: uuid.UUID
    version_token: str
    receipts: list[str]
    attestation: str
    approved_by: str
    produced_by: str


class ReceiptRequest(BaseModel):
    """§8.6 POST /evidence/receipts payload (R5)."""

    changeset_id: uuid.UUID


class ReceiptResponse(BaseModel):
    """§8.6 POST /evidence/receipts response.

    ``receipt`` is SHA-256(bundle+fingerprint+viewer+time).
    """

    receipt: str


class RunProgress(BaseModel):
    """§8.6 GET /runs/{id}/progress response (R16, §8.4)."""

    done: int
    total: int
    slice: str | None = None
    failed: int
    cost_so_far: Decimal


class ListParams(BaseModel):
    """Pagination/filter/sort params for list endpoints — same payload CLI + Web (R21)."""

    page: int = 1
    page_size: int = 50
    sort: str | None = None
    filter: str | None = None


class CrossFingerprintRefusal(BaseModel):
    """Cross-fingerprint compare refusal payload (R19).

    Returned when a client attempts to compare results across different fingerprints.
    """

    component_diff: dict[str, Any]
    suggested_action: str
