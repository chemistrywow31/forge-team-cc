"""Pydantic schemas for golden-set governance (R9, R7, R10, R21).

Shapes defined here:
  GoldenSetCreate         POST /golden-sets payload
  GoldenSetView           GET  /golden-sets/{id} response
  GoldenItemCreate        POST /golden-sets/{id}/items payload
  GoldenItemView          GET  /golden-sets/{id}/items/{item_id} response
  ContaminationScreenResult  contamination screen outcome (R10)

provenance is a string ∈ {production, expert, synthetic}; enforcement at the
DB layer (provenance_kind ENUM) and app layer (golden/provenance.py, R9).
ground_truth_author_kind is validated by set_ground_truth() before write (R7).

Source: spec-delta.md §R9, §R7, §R10; design.md §"Data model — DDL sketch",
        §"API surface".
Milestones: M3-T01 (m3-goldenset-judge.md), M3-T03 (m3-contamination.md).
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class GoldenSetCreate(BaseModel):
    """POST /golden-sets payload."""

    version: str


class GoldenSetView(BaseModel):
    """GET /golden-sets/{id} response."""

    id: uuid.UUID
    version: str


class GoldenItemCreate(BaseModel):
    """POST /golden-sets/{id}/items payload.

    provenance MUST be one of: production | expert | synthetic (R9).
    ground_truth_author_kind MUST be 'human_sme' for ground_truth writes (R7).
    """

    golden_set_id: uuid.UUID
    provenance: str
    ground_truth: str | None = None
    ground_truth_author_kind: str | None = None
    labels: dict[str, Any] | None = None
    kappa: Decimal | None = None


class GoldenItemView(BaseModel):
    """GET /golden-sets/{id}/items/{item_id} response."""

    id: uuid.UUID
    golden_set_id: uuid.UUID
    provenance: str
    ground_truth: str | None = None
    ground_truth_author_kind: str | None = None
    labels: dict[str, Any] | None = None
    kappa: Decimal | None = None


class ContaminationScreenResult(BaseModel):
    """Contamination screen outcome returned alongside or before admission (R10).

    Mirrors the fields of litmus.golden.contamination.ContaminationResult so
    that the API surface can serialise a screening result directly.

    Fields:
        admitted:       True iff the item passed all checks and is accepted.
        similarity:     Max cosine similarity to any existing item; None when
                        no existing items were present.
        matched_item_id: Index within the compared set of the closest item;
                        None when no near-duplicate was detected.
        memorized:      True iff the memorization probe flagged the item.
    """

    admitted: bool
    similarity: float | None = None
    matched_item_id: int | None = None
    memorized: bool = False
