"""Integration tests: cross-fingerprint compare refusal — M2-T02r.

TC-R19-b (R19): comparing two runs/baselines whose configuration fingerprints
    differ must be refused with a structured payload that names every changed
    component and supplies a non-empty suggested_action.

This file FAILS to collect until M2-T02 creates
    src/litmus/api/routers/baseline.py
and exposes ``compare_fingerprints`` from it.

The correct failure reason (RED state) is:
    ModuleNotFoundError: No module named 'litmus.api.routers.baseline'

When the module exists but the test body fails, the failure reason changes to
a behavioral assertion mismatch — that is the intermediate state the
implementer should fix before TC-R19-b can go GREEN.

Requirements: R19 (cross-fingerprint refusal; component_diff + suggested_action).
Source spec §5.4/§8.4/§8.6; design.md §API surface
    ("Cross-fingerprint compare → refusal payload {component_diff,
     suggested_action}").
Milestone: M2 (plan/m2-runner-baseline.md task M2-T02r).

Implementation note for M2-T02
-------------------------------
Expose from ``litmus.api.routers.baseline``:

    def compare_fingerprints(
        fp_a: str,
        fp_b: str,
        components_a: Mapping[str, Any],
        components_b: Mapping[str, Any],
    ) -> dict[str, Any]:
        \"\"\"Return a refusal payload when fingerprints differ.

        Returns:
            {
                "component_diff": {key: (val_a, val_b), ...},   # changed keys only
                "suggested_action": "rebuild-baseline" | "open-ChangeSet",
            }
        Raises ValueError if fp_a == fp_b (identical fingerprints; no diff).
        \"\"\"
        ...
"""

from __future__ import annotations

import pytest

from litmus.runner.fingerprint import fingerprint

# Module-level import — fails with ModuleNotFoundError until M2-T02 creates
# src/litmus/api/routers/baseline.py.  That is the intended RED anchor: pytest
# will report the entire module as a collection error, which is the correct
# "fails for the right reason" (no refusal path implemented).
from litmus.api.routers.baseline import compare_fingerprints  # RED anchor

# ---------------------------------------------------------------------------
# Shared base components (§3 seven-component set)
# ---------------------------------------------------------------------------

_BASE: dict[str, object] = {
    "prompt": "Evaluate this response for quality and accuracy.",
    "model_id": "claude-3-opus-20240229",
    "model_version": "2024-02-29",
    "params": {"temperature": 0.0, "max_tokens": 512},
    "rubric_version": "v1.0.0",
    "dataset_version": "golden-v3",
    "judge_fingerprint": "deadbeef00000001",
}


# ---------------------------------------------------------------------------
# TC-R19-b: refusal payload contains component_diff + suggested_action
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "changed_key, new_value",
    [
        ("model_id", "gpt-4-turbo"),
        ("prompt", "A completely different judge prompt."),
        ("rubric_version", "v2.0.0"),
        ("dataset_version", "golden-v4"),
        ("judge_fingerprint", "cafebabe99999999"),
    ],
    ids=["model_id", "prompt", "rubric_version", "dataset_version", "judge_fingerprint"],
)
def test_cross_fingerprint_compare_refused_with_component_diff(
    changed_key: str,
    new_value: object,
) -> None:
    """Given two runs whose configs share all but one §3 component,
    When compare_fingerprints is called with their fingerprints and components,
    Then a refusal payload is returned containing:
      - ``component_diff``: a mapping that names the changed component key,
      - ``suggested_action``: one of 'rebuild-baseline' or 'open-ChangeSet'.

    TC-R19-b | R19 | source spec §5.4/§8.4/§8.6.

    RED state: ModuleNotFoundError: No module named 'litmus.api.routers.baseline'
    (fails at collection time, before this function body executes).
    """
    components_a: dict[str, object] = dict(_BASE)
    components_b: dict[str, object] = {**_BASE, changed_key: new_value}

    fp_a = fingerprint(components_a)
    fp_b = fingerprint(components_b)

    # Precondition: the changed component must actually produce a different hash.
    assert fp_a != fp_b, (
        f"Precondition violated: changing '{changed_key}' must produce a different "
        f"fingerprint; got the same hash ({fp_a!r})"
    )

    refusal = compare_fingerprints(fp_a, fp_b, components_a, components_b)

    # --- Payload structure ---
    assert isinstance(refusal, dict), (
        f"compare_fingerprints must return a dict; got {type(refusal).__name__}"
    )
    assert "component_diff" in refusal, (
        f"Refusal payload must include 'component_diff'; got keys: {sorted(refusal)}"
    )
    assert "suggested_action" in refusal, (
        f"Refusal payload must include 'suggested_action'; got keys: {sorted(refusal)}"
    )

    # --- component_diff must be non-empty and name the changed key ---
    diff = refusal["component_diff"]
    assert diff, (
        "component_diff must be non-empty when fingerprints differ"
    )
    assert changed_key in diff, (
        f"component_diff must name the changed component '{changed_key}'; "
        f"got diff keys: {sorted(diff) if isinstance(diff, dict) else diff!r}"
    )

    # --- suggested_action must be a non-empty recognised value ---
    action = refusal["suggested_action"]
    assert action in {"rebuild-baseline", "open-ChangeSet"}, (
        f"suggested_action must be 'rebuild-baseline' or 'open-ChangeSet'; "
        f"got: {action!r}"
    )
