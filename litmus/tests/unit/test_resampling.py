"""RED tests: K-resampling and per-slice-verdict discipline — TC-M4-14d, TC-M4-14e (R14).

Confirms observable behaviors:
  (1) resample(items) uses K=3 by default (TC-M4-14d).
  (2) resample(items, k=N) respects an explicit k (TC-M4-14d edge).
  (3) slice_verdicts() returns one verdict per named slice (TC-M4-14e).
  (4) aggregate() carries decisional=False — navigation-only, never a gate (TC-M4-14e).

Fails with ModuleNotFoundError until M4-T02 implements
  src/litmus/stats/resampling.py

Milestone: M4, plan/m4a-stats-core.md task M4-T02r.
"""

from __future__ import annotations

import pytest

# RED: litmus.stats.resampling does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.stats.resampling'
from litmus.stats.resampling import aggregate, resample, slice_verdicts

# ---------------------------------------------------------------------------
# Minimal fixtures
# ---------------------------------------------------------------------------


def _items(n: int = 10) -> list[int]:
    """Deterministic list of n items (no randomness needed in the fixture)."""
    return list(range(n))


def _slice_scores() -> dict[str, list[float]]:
    """Two named slices with clear verdict direction for observable-behavior assertions.

    slice_a: scores clustered near 0.90 → expected to pass any reasonable threshold.
    slice_b: scores clustered near 0.50 → expected to fail any reasonable threshold.
    """
    return {
        "slice_a": [0.90, 0.91, 0.89, 0.88, 0.92],
        "slice_b": [0.50, 0.51, 0.49, 0.48, 0.52],
    }


# ---------------------------------------------------------------------------
# TC-M4-14d happy path: default K=3
# ---------------------------------------------------------------------------


def test_resample_default_k_is_3() -> None:
    """resample(items) with no k argument returns exactly 3 resampled sets.

    Given  a list of evaluation items.
    When   resample(items) is called without specifying k.
    Then   exactly 3 resampled sets are returned (K=3 default).

    TC-M4-14d | R14 K-resampling default K=3.
    """
    result = resample(_items())
    assert len(result) == 3, (
        f"Default K must be 3; resample(items) returned {len(result)} sets"
    )


def test_resample_each_set_is_nonempty() -> None:
    """Each of the 3 default resampled sets is non-empty.

    Given  a list of 10 items.
    When   resample(items) is called.
    Then   each of the 3 returned sets contains at least one item.

    TC-M4-14d (happy: sets non-empty) | R14 K-resampling.
    """
    result = resample(_items(10))
    for i, s in enumerate(result):
        assert len(s) > 0, f"Resampled set {i} is empty; expected non-empty"


# ---------------------------------------------------------------------------
# TC-M4-14d edge: explicit k overrides default
# ---------------------------------------------------------------------------


def test_resample_explicit_k_5_returns_5_sets() -> None:
    """resample(items, k=5) returns exactly 5 resampled sets.

    Given  a list of items and explicit k=5.
    When   resample(items, k=5) is called.
    Then   exactly 5 resampled sets are returned.

    TC-M4-14d (edge: explicit k) | R14 K-resampling.
    """
    result = resample(_items(), k=5)
    assert len(result) == 5, (
        f"resample(items, k=5) must return 5 sets; got {len(result)}"
    )


# ---------------------------------------------------------------------------
# TC-M4-14d adversarial: k=0 or k=1 must raise or return correctly
# ---------------------------------------------------------------------------


def test_resample_k_must_be_positive() -> None:
    """resample(items, k=0) raises — zero resamples is not a valid gate.

    Given  an explicit k=0.
    When   resample(items, k=0) is called.
    Then   a ValueError (or similar) is raised.

    TC-M4-14d (adversarial: k=0 invalid) | R14 K-resampling.
    """
    with pytest.raises((ValueError, AssertionError)):
        resample(_items(), k=0)


# ---------------------------------------------------------------------------
# TC-M4-14e happy path: per-slice verdict dict
# ---------------------------------------------------------------------------


def test_slice_verdicts_returns_per_slice_dict() -> None:
    """slice_verdicts() returns one verdict entry per named slice.

    Given  a dict mapping slice names to score lists (two slices).
    When   slice_verdicts(results) is called.
    Then   the returned dict has one key per slice name.

    TC-M4-14e | R14 per-slice verdict is the gate.
    """
    results = _slice_scores()
    verdicts = slice_verdicts(results)

    assert set(verdicts.keys()) == set(results.keys()), (
        f"slice_verdicts must return one entry per slice; "
        f"expected keys {set(results.keys())!r}, got {set(verdicts.keys())!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-14e: aggregate is navigation-only (decisional=False)
# ---------------------------------------------------------------------------


def test_aggregate_is_not_decisional() -> None:
    """aggregate() carries decisional=False — navigation-only, never the gate input.

    Given  per-slice results with two distinct slices.
    When   aggregate(results) is called.
    Then   the returned object exposes .decisional == False.

    TC-M4-14e | R14 aggregate is navigation-only and never a gate input.
    """
    results = _slice_scores()
    agg = aggregate(results)

    assert hasattr(agg, "decisional"), (
        "aggregate() result must expose a 'decisional' attribute"
    )
    assert agg.decisional is False, (
        f"aggregate must be navigation-only (decisional=False); "
        f"got decisional={agg.decisional!r}"
    )


def test_slice_verdicts_is_the_gate_not_aggregate() -> None:
    """Verify that per-slice verdicts (not the aggregate) drive the gate decision.

    Given  two slices with different verdict directions (pass / fail).
    When   slice_verdicts() is called and the aggregate is computed.
    Then   slice_verdicts returns per-slice results, not an aggregate;
           the aggregate's decisional attribute is False confirming it is
           not the gate basis.

    TC-M4-14e (adversarial: aggregate cannot override per-slice) | R14.
    """
    results = _slice_scores()
    verdicts = slice_verdicts(results)
    agg = aggregate(results)

    # Each named slice must be present in the verdicts
    for slice_name in results:
        assert slice_name in verdicts, (
            f"Slice '{slice_name}' missing from slice_verdicts output"
        )

    # The aggregate is structurally forbidden from being the gate
    assert agg.decisional is False, (
        "aggregate.decisional must be False; the aggregate is never the gate input"
    )
