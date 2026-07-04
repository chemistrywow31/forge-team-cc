"""Baseline ledger router — M2-T02 (R19).

Public API
----------
compare_fingerprints(fp_a, fp_b, components_a, components_b) -> dict
    Return a cross-fingerprint refusal payload.  Single-sourced so that
    CLI (``litmus baseline verify``) and the HTTP endpoint share the same
    logic (R21 no defense gap).

HTTP routes (registered in app.py):
  GET /baseline/{fingerprint}         — show a baseline ledger entry
  GET /baseline/{fingerprint}/verify  — verify baseline integrity

Requirements: R19 (cross-fingerprint refusal; component_diff +
    suggested_action); R21 (CLI/Web same payload).
Source spec §5.4/§8.4/§8.6; design.md §API surface.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter

# Keys whose change implies a fundamental runner reconfiguration — the run
# results cannot be compared without first rebuilding the baseline with the
# new configuration.
_REBUILD_KEYS: frozenset[str] = frozenset(
    {"model_id", "model_version", "params", "judge_fingerprint"}
)


def compare_fingerprints(
    fp_a: str,
    fp_b: str,
    components_a: Mapping[str, Any],
    components_b: Mapping[str, Any],
) -> dict[str, Any]:
    """Return a refusal payload when two fingerprints differ.

    Diffs *components_a* against *components_b* key by key.  The
    ``suggested_action`` is ``'rebuild-baseline'`` when any runner-config
    component changed (model_id, model_version, params, judge_fingerprint),
    or ``'open-ChangeSet'`` when only spec/dataset components changed
    (prompt, rubric_version, dataset_version).

    Args:
        fp_a: SHA-256 fingerprint of configuration A.
        fp_b: SHA-256 fingerprint of configuration B.
        components_a: The 7 §3 component mapping for configuration A.
        components_b: The 7 §3 component mapping for configuration B.

    Returns:
        ``{"component_diff": {key: (val_a, val_b), ...}, "suggested_action": ...}``
        where ``component_diff`` contains only the changed keys.

    Raises:
        ValueError: if ``fp_a == fp_b`` (identical fingerprints; nothing to diff).
    """
    if fp_a == fp_b:
        raise ValueError(
            f"Fingerprints are identical ({fp_a!r}); cross-fingerprint diff "
            "requires two distinct fingerprints."
        )

    all_keys = sorted(set(components_a) | set(components_b))
    diff: dict[str, tuple[Any, Any]] = {
        k: (components_a.get(k), components_b.get(k))
        for k in all_keys
        if components_a.get(k) != components_b.get(k)
    }

    action: str
    if any(k in _REBUILD_KEYS for k in diff):
        action = "rebuild-baseline"
    else:
        action = "open-ChangeSet"

    return {"component_diff": diff, "suggested_action": action}


# ---------------------------------------------------------------------------
# FastAPI router — baseline ledger read paths (R19/R21)
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/baseline", tags=["baseline"])


@router.get("/{fingerprint}")
def show_baseline(fingerprint: str) -> dict[str, Any]:
    """GET /baseline/{fingerprint} — show baseline ledger entry.

    Full DB-backed read arrives in M2-T03+; this stub confirms the route
    exists so the CLI can call the same endpoint (R21).
    """
    return {
        "fingerprint": fingerprint,
        "status": "stub — full ledger read in M2-T03+",
    }


@router.get("/{fingerprint}/verify")
def verify_baseline(fingerprint: str) -> dict[str, Any]:
    """GET /baseline/{fingerprint}/verify — verify baseline integrity.

    Integrity check (fingerprint-vs-stored-components match) arrives in
    M2-T03+; this stub confirms the route exists (R21).
    """
    return {
        "fingerprint": fingerprint,
        "verified": False,
        "status": "stub — M2-T03+",
    }
