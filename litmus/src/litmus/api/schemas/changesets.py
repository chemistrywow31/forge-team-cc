"""ChangeSet request / response schemas (M4-T04, R13).

§5.1 trigger matrix: diff_kind ∈ {prompt, model, rubric, dataset, judge}.
§4.2 lifecycle: opened → regression_running (immediate on open).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChangeSetOpenRequest(BaseModel):
    """POST /changesets request body.

    diff_kind:    One of the 5 §5.1 change classes (prompt/model/rubric/dataset/judge).
    diff_payload: The change description (old/new text, changed flag, etc.).
    baseline_id:  UUID string of the Baseline to regress against (R13).
    """

    diff_kind: str = Field(..., description="Change class per §5.1 trigger matrix.")
    diff_payload: dict[str, Any] = Field(..., description="The change payload.")
    baseline_id: str = Field(..., description="UUID of the Baseline to regress against.")


class SlicePairedResult(BaseModel):
    """Paired difference result for one evaluation slice (R13, R14)."""

    delta: float
    ci_lower: float
    ci_upper: float


class ChangeSetOpenResponse(BaseModel):
    """POST /changesets response (§4.2: immediately opens in regression_running)."""

    id: str
    status: str  # "regression_running" per §4.2
    baseline_id: str
    declared_actions: list[str]


class ChangeSetResultResponse(BaseModel):
    """GET /changesets/{id}/result response (R13 paired diff per slice)."""

    paired_diff: dict[str, SlicePairedResult]
