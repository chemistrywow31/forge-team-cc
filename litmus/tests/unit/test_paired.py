"""RED tests: paired-difference discipline — TC-M4-14a (R13, R14).

Confirms two observable behaviors:
  (1) paired_diff() returns a PairedResult with delta, CI, p_value, significant.
  (2) compare() raises OverlappingCIComparisonError for any two bare CI tuples.

Fails with ModuleNotFoundError until M4-T01 implements
  src/litmus/stats/paired.py

Milestone: M4, plan/m4a-stats-core.md task M4-T01r.
"""

from __future__ import annotations

import random

import pytest

# RED: litmus.stats.paired does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.stats.paired'
from litmus.stats.paired import OverlappingCIComparisonError, compare, paired_diff

# ---------------------------------------------------------------------------
# Deterministic fixed-seed fixture
# ---------------------------------------------------------------------------


def _paired_sample(
    seed: int = 42,
    n: int = 30,
    shift: float = 0.5,
) -> tuple[list[float], list[float]]:
    """Fixed-seed paired sample: a[i]~N(5,1); b[i]~N(a[i]+shift, 0.1).

    n=30, shift=0.5, noise_std=0.1 → t≈27 → p≈0 → clearly significant.
    No external randomness dependency; same output on every Python run.
    """
    rng = random.Random(seed)
    a = [rng.gauss(5.0, 1.0) for _ in range(n)]
    b = [rng.gauss(x + shift, 0.1) for x in a]
    return a, b


# ---------------------------------------------------------------------------
# TC-M4-14a: paired-only path
# ---------------------------------------------------------------------------


def test_paired_diff_returns_delta_ci_significance() -> None:
    """Fixed-seed paired sample → PairedResult with delta>0, CI brackets delta, significant.

    Given  a deterministic paired sample (seed=42, n=30, shift≈0.5).
    When   paired_diff(a, b) is called.
    Then   result carries .delta>0, .ci brackets delta, .p_value<0.05,
           .significant is True.

    TC-M4-14a | R13/R14 paired-only path.
    """
    a, b = _paired_sample()
    result = paired_diff(a, b)

    assert hasattr(result, "delta"), "PairedResult missing .delta"
    assert hasattr(result, "ci"), "PairedResult missing .ci"
    assert hasattr(result, "p_value"), "PairedResult missing .p_value"
    assert hasattr(result, "significant"), "PairedResult missing .significant"
    # b is shifted above a by ≈0.5 in expectation
    assert result.delta > 0, f"Expected delta>0 (b above a); got {result.delta!r}"
    # CI must form a valid interval that brackets delta
    assert result.ci[0] < result.delta < result.ci[1], (
        f"CI {result.ci!r} does not bracket delta {result.delta!r}"
    )
    # n=30, effect≈0.5, noise_std=0.1 → trivially significant
    assert result.p_value < 0.05, f"Expected p_value<0.05; got {result.p_value!r}"
    assert result.significant is True, "Expected significant=True for clear shift fixture"


# ---------------------------------------------------------------------------
# TC-M4-14a: overlapping-CI-forbidden guard
# ---------------------------------------------------------------------------


def test_overlapping_ci_comparison_raises() -> None:
    """compare() with two bare CI tuples raises OverlappingCIComparisonError.

    Given  two overlapping bare CIs (4.5–5.5) and (4.8–5.8) (not paired data).
    When   compare is called with those CI bounds.
    Then   OverlappingCIComparisonError is raised; no comparison is produced.

    TC-M4-14a | R14 overlapping-CI-forbidden guard.
    """
    with pytest.raises(OverlappingCIComparisonError):
        compare((4.5, 5.5), (4.8, 5.8))
