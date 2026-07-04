"""Pydantic schemas for golden-set governance (R9, R7, R10, R8, R21).

Shapes defined here:
  GoldenSetCreate         POST /golden-sets payload
  GoldenSetView           GET  /golden-sets/{id} response
  GoldenItemCreate        POST /golden-sets/{id}/items payload
  GoldenItemView          GET  /golden-sets/{id}/items/{item_id} response
  ContaminationScreenResult  contamination screen outcome (R10)
  KappaReport             κ computation result for CLI + Web (R8, R21)
  PromotionRefusal        silver→gold promotion blocked payload (R8, R21)

provenance is a string ∈ {production, expert, synthetic}; enforcement at the
DB layer (provenance_kind ENUM) and app layer (golden/provenance.py, R9).
ground_truth_author_kind is validated by set_ground_truth() before write (R7).

Source: spec-delta.md §R9, §R7, §R10, §R8; design.md §"Data model — DDL sketch",
        §"API surface".
Milestones: M3-T01 (m3-goldenset-judge.md), M3-T03 (m3-contamination.md),
            M3-T04 (m3-kappa-promote.md).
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


class KappaReport(BaseModel):
    """κ computation result returned by `dataset kappa` (R8, R21).

    Identical shape for CLI + Web (design.md §"CLI command map": dataset kappa).

    Fields:
        batch_id:      Identifies the closed batch this report was computed from.
        kappa:         Aggregate Cohen's κ across all dimensions (mean of
                       per-dimension kappas).
        threshold:     The silver→gold gate value (always 0.8 per R8).
        per_dimension: Per-dimension breakdown mapping dimension name → κ value.
        promotable:    True iff aggregate κ ≥ threshold.
    """

    batch_id: str
    kappa: float
    threshold: float = 0.8
    per_dimension: dict[str, float] = {}
    promotable: bool = False


class PromotionRefusal(BaseModel):
    """Silver→gold promotion blocked payload (R8, R21).

    Returned by `dataset promote` when κ < 0.8.  Same shape for CLI + Web
    (R21 enforcement-only-at-API/DB, design.md §"Affected components").

    Fields:
        kappa:      The computed aggregate κ that failed the gate.
        threshold:  The gate value (always 0.8 per R8).
        message:    Human-readable reason for the refusal.
    """

    kappa: float
    threshold: float = 0.8
    message: str = "κ below silver→gold promotion threshold; dual annotation required."
