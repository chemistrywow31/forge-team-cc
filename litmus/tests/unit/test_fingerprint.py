"""RED tests for the §3 fingerprint computation — M2-T01r.

TC-FP-1 (R6/R19): same 7 §3 components → same hash (determinism / order-stability).
TC-FP-2 (R6/R19): changing any one of the 7 components produces a different hash.

Both tests FAIL until M2-T01 implements
  src/litmus/runner/fingerprint.py
The correct failure reason is:
  ModuleNotFoundError: No module named 'litmus.runner'

Requirements: R6 (fingerprint-change void), R19 (cross-fingerprint compare refusal).
Milestone: M2 (plan/m2-runner-baseline.md task M2-T01r).
"""

from __future__ import annotations

import pytest

from litmus.runner.fingerprint import fingerprint  # fails until M2-T01

# ---------------------------------------------------------------------------
# Canonical base components — all 7 from §3 / design.md
# ---------------------------------------------------------------------------

BASE_COMPONENTS: dict[str, object] = {
    "prompt": "You are a judge. Evaluate the following response carefully.",
    "model_id": "claude-3-opus-20240229",
    "model_version": "2024-02-29",
    "params": {"temperature": 0.0, "max_tokens": 256},
    "rubric_version": "v1.0.0",
    "dataset_version": "golden-v2",
    "judge_fingerprint": "abc123def456cafe",
}


# ---------------------------------------------------------------------------
# TC-FP-1: determinism — same inputs → same output, called twice
# ---------------------------------------------------------------------------


def test_fingerprint_same_components_returns_same_hash() -> None:
    """Given the same 7 §3 components, When fingerprint() is called twice,
    Then both calls return an identical non-empty string.

    TC-FP-1 | R6/R19 | design.md §"Data model" (fingerprint UNIQUE);
    source spec §3 fingerprint formula.
    """
    first = fingerprint(BASE_COMPONENTS)
    second = fingerprint(BASE_COMPONENTS)
    assert isinstance(first, str) and first, "fingerprint() must return a non-empty string"
    assert first == second, (
        "Same 7 components must always produce the same fingerprint (determinism)"
    )


# ---------------------------------------------------------------------------
# TC-FP-2: sensitivity — any single-component change → different hash
#           parametrized: one case per of the 7 §3 named components
# ---------------------------------------------------------------------------

_CHANGED_VALUES: dict[str, object] = {
    "prompt": "A completely different prompt.",
    "model_id": "gpt-4o",
    "model_version": "2024-05-13",
    "params": {"temperature": 0.1, "max_tokens": 512},
    "rubric_version": "v2.0.0",
    "dataset_version": "golden-v3",
    "judge_fingerprint": "000000000000dead",
}


@pytest.mark.parametrize("changed_key", list(_CHANGED_VALUES.keys()))
def test_fingerprint_single_component_change_produces_different_hash(
    changed_key: str,
) -> None:
    """Given the 7 base components with exactly one component changed,
    When fingerprint() is called, Then the result differs from the base hash.

    TC-FP-2 | R6/R19 | design.md §"Data model"; source spec §3.
    Parametrized: one assertion per component (7 total — all must differ).
    """
    base_hash = fingerprint(BASE_COMPONENTS)

    modified = {**BASE_COMPONENTS, changed_key: _CHANGED_VALUES[changed_key]}
    modified_hash = fingerprint(modified)

    assert modified_hash != base_hash, (
        f"Changing '{changed_key}' must produce a different fingerprint; "
        f"both returned {base_hash!r}"
    )
