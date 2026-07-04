"""TC-M3-04, TC-M3-05: judge calibration gate (R11).

RED state: ModuleNotFoundError at collection — litmus.judge.calibration does
not exist yet (the judge/ package is created in M3-T02).

Right failure reason per the plan: ModuleNotFoundError: No module named
'litmus.judge' — not a typo or assertion error.

Requirements:
  R11 (spec-delta.md): The system MUST block all scoring by a JudgeConfig
      until its calibration report meets the P/R threshold.  MUST pin the
      judge version.  MUST force meta-regression recalibration on any judge
      model/prompt/param change before scoring resumes.

Design: design.md §"Data model": judge_calibration(precision, recall, passed
        bool); src/litmus/judge/calibration.py (M3-T02).
Milestone: M3 (plan/m3-goldenset-judge.md task M3-T02r).
"""

from __future__ import annotations

import pytest

# ----- These imports FAIL until M3-T02 creates src/litmus/judge/calibration.py -----
from litmus.judge.calibration import CalibrationRequired, assert_scorable  # noqa: E402


# ---------------------------------------------------------------------------
# TC-M3-04: uncalibrated JudgeConfig refused for scoring (R11 scenario 1)
# ---------------------------------------------------------------------------


def test_uncalibrated_judge_refuses_scoring_run() -> None:
    """TC-M3-04 — a JudgeConfig with no passing calibration is refused (R11).

    Given:  a judge_fingerprint that has never been calibrated (no entry in
            judge_calibration with passed=True for this fingerprint)
    When:   assert_scorable(judge_fingerprint, passing_calibrations=frozenset())
            is called (empty calibration set — no passing record exists)
    Then:   CalibrationRequired is raised; scoring is blocked

    R11 (spec-delta.md): "block all scoring by a JudgeConfig until its
    calibration report meets the P/R threshold."
    """
    fingerprint = "fp-never-calibrated-001"

    with pytest.raises(CalibrationRequired) as exc_info:
        assert_scorable(
            judge_fingerprint=fingerprint,
            passing_calibrations=frozenset(),
        )

    msg = str(exc_info.value).lower()
    assert (
        "calibrat" in msg
        or fingerprint in str(exc_info.value)
    ), (
        "CalibrationRequired message must mention calibration or the fingerprint; "
        f"got: {exc_info.value!r}"
    )


# ---------------------------------------------------------------------------
# TC-M3-05: prompt/param change (new fingerprint) forces recalibration (R11 scenario 2)
# ---------------------------------------------------------------------------


def test_prompt_change_forces_recalibration_before_scoring() -> None:
    """TC-M3-05 — a changed fingerprint is refused until fresh calibration passes (R11).

    Given:  an old JudgeConfig fingerprint 'fp-old-001' that has a passing
            calibration record (simulated via passing_calibrations parameter)
    And:    the judge prompt changes, producing a new fingerprint 'fp-new-002'
            (the new fingerprint has NO passing calibration)
    When:   assert_scorable(new_fingerprint, passing_calibrations=frozenset([old_fp]))
            is called — the old calibration exists but not for the new fingerprint
    Then:   CalibrationRequired is raised; the old calibration is not carried over

    R11 (spec-delta.md): "MUST force meta-regression recalibration on any
    judge model/prompt/param change before scoring resumes."
    """
    old_fingerprint = "fp-old-001"
    new_fingerprint = "fp-new-prompt-002"  # new fingerprint after prompt change

    # Passing calibrations only contains the OLD fingerprint (the changed one).
    with pytest.raises(CalibrationRequired):
        assert_scorable(
            judge_fingerprint=new_fingerprint,
            passing_calibrations=frozenset([old_fingerprint]),
        )
