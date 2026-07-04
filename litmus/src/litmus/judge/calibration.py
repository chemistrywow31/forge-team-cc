"""judge/calibration.py — Calibration gate and temperature lock (R11, R12).

R11: The system MUST block all scoring by a JudgeConfig until its calibration
     report meets the P/R threshold.  MUST pin the judge version and MUST force
     meta-regression recalibration on any judge model/prompt/param change before
     scoring resumes.

R12: The system MUST reject or clamp any judge invocation with temperature
     outside 0–0.1.

Design: design.md §"Data model" — judge_calibration(precision, recall, passed
        bool); §"CLI command map" — judge calibrate.
"""

from __future__ import annotations

from collections.abc import Container


class CalibrationRequired(Exception):
    """Raised when a JudgeConfig has no passing calibration for a given fingerprint.

    R11: scoring is blocked until calibration passes P/R threshold.
    """


def assert_scorable(
    *,
    judge_fingerprint: str,
    passing_calibrations: Container[str],
) -> None:
    """Raise CalibrationRequired if the fingerprint has no passing calibration (R11).

    Args:
        judge_fingerprint:    The current fingerprint of the JudgeConfig
                              (derived from model + version + prompt + params).
        passing_calibrations: A container (e.g. frozenset) of fingerprints that
                              have an existing passing calibration record
                              (judge_calibration.passed = True).

    Raises:
        CalibrationRequired: When judge_fingerprint is not in passing_calibrations,
                             i.e. the judge has not been calibrated for the current
                             config or the config has changed since last calibration.
    """
    if judge_fingerprint not in passing_calibrations:
        raise CalibrationRequired(
            f"JudgeConfig fingerprint '{judge_fingerprint}' has no passing calibration. "
            "Run 'litmus judge calibrate' before requesting a scoring Run (R11). "
            "Any change to model/prompt/params produces a new fingerprint and requires "
            "recalibration before scoring resumes."
        )


def assert_temperature(t: float) -> None:
    """Raise ValueError if temperature t is outside the [0.0, 0.1] lock (R12).

    Args:
        t: The temperature value to validate.

    Raises:
        ValueError: When t < 0.0 or t > 0.1, i.e. outside the 0–0.1 lock window.
    """
    if t < 0.0 or t > 0.1:
        raise ValueError(
            f"Judge temperature {t!r} is outside the 0–0.1 lock range (R12). "
            "Set temperature to a value in [0.0, 0.1] before dispatching a judge call."
        )
