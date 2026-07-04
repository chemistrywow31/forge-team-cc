"""Baseline ledger schemas — M2-T02 (R19).

BaselineView: read-only view of a single baseline ledger entry.
CrossFingerprintRefusal: refusal payload for a cross-fingerprint compare
    request (source spec §8.6; design.md §API surface
    "Cross-fingerprint compare → refusal payload {component_diff,
    suggested_action}").
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class BaselineView(BaseModel):
    """Read-only projection of a baseline ledger row.

    All fields except ``id`` and ``fingerprint`` are nullable because the
    baseline row is inserted before the associated run completes (the
    ``result_set_ref`` is back-filled later).
    """

    id: str
    fingerprint: str
    standard_version_id: str | None = None
    target_config_id: str | None = None
    result_set_ref: str | None = None


class CrossFingerprintRefusal(BaseModel):
    """Refusal payload when two runs carry differing configuration fingerprints.

    Returned by ``compare_fingerprints`` (routers/baseline.py) and as the
    HTTP response body for cross-fingerprint compare requests.

    Attributes:
        component_diff: Mapping of changed §3 component keys to
            ``(value_a, value_b)`` tuples (changed keys only).
        suggested_action: One of ``'rebuild-baseline'`` (runner-config
            component changed) or ``'open-ChangeSet'`` (spec/dataset
            component changed).
    """

    component_diff: dict[str, tuple[Any, Any]]
    suggested_action: str
