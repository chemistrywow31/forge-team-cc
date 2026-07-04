"""Pydantic schemas for golden-set governance (R9, R7, R21).

Shapes defined here:
  GoldenSetCreate    POST /golden-sets payload
  GoldenSetView      GET  /golden-sets/{id} response
  GoldenItemCreate   POST /golden-sets/{id}/items payload
  GoldenItemView     GET  /golden-sets/{id}/items/{item_id} response

provenance is a string ∈ {production, expert, synthetic}; enforcement at the
DB layer (provenance_kind ENUM) and app layer (golden/provenance.py, R9).
ground_truth_author_kind is validated by set_ground_truth() before write (R7).

Source: spec-delta.md §R9, §R7; design.md §"Data model — DDL sketch".
Milestone: M3-T01 (m3-goldenset-judge.md).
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
