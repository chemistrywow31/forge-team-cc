"""RED tests: ScoreResult CI discipline — TC-M4-14c (R14).

Confirms two observable behaviors:
  (1) ScoreResult(mean, ci_lower, ci_upper, n) exposes CI bounds.
  (2) Constructing ScoreResult without CI bounds raises.

Fails with ModuleNotFoundError until M4-T01 implements
  src/litmus/stats/ci.py

Milestone: M4, plan/m4a-stats-core.md task M4-T01r.
"""

from __future__ import annotations

import pytest

# RED: litmus.stats.ci does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.stats.ci'
from litmus.stats.ci import ScoreResult

# ---------------------------------------------------------------------------
# TC-M4-14c: CI-on-every-score
# ---------------------------------------------------------------------------


def test_score_result_exposes_ci() -> None:
    """ScoreResult(mean, ci_lower, ci_upper, n) exposes all four attributes.

    Given  ScoreResult is constructed with all required CI fields.
    When   attributes are accessed.
    Then   mean, ci_lower, ci_upper, n are present, correct, and form a
           valid interval (ci_lower < ci_upper).

    TC-M4-14c | R14 CI-on-every-score.
    """
    sr = ScoreResult(mean=0.75, ci_lower=0.70, ci_upper=0.80, n=30)

    assert sr.mean == pytest.approx(0.75)
    assert sr.ci_lower == pytest.approx(0.70)
    assert sr.ci_upper == pytest.approx(0.80)
    assert sr.n == 30
    assert sr.ci_lower < sr.ci_upper, "CI must form a valid interval (lower < upper)"


def test_score_result_bare_mean_raises() -> None:
    """ScoreResult without CI bounds raises — no bare-mean construction allowed.

    Given  a caller attempts ScoreResult(mean=0.75) without CI fields.
    When   the constructor is called.
    Then   TypeError or ValueError is raised (CI is mandatory, not optional).

    TC-M4-14c | R14 CI-mandatory, no bare-mean ScoreResult.
    """
    with pytest.raises((TypeError, ValueError)):
        ScoreResult(mean=0.75)  # type: ignore[call-arg]
