"""api/schemas/judge.py — Pydantic request/response shapes for judge calibration (R11, R12).

Same payload for CLI and Web (R21).  Calibration report shape mirrors
judge_calibration table; refusal payload surfaces the blocking reason.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class CalibrationReport(BaseModel):
    """Response body for a completed calibration run (judge calibrate)."""

    judge_fingerprint: str = Field(
        ..., description="Fingerprint of the JudgeConfig that was calibrated."
    )
    precision: Decimal | None = Field(None, description="Precision measured on the golden set.")
    recall: Decimal | None = Field(None, description="Recall measured on the golden set.")
    passed: bool = Field(..., description="True when P/R threshold is met; scoring is now allowed.")


class CalibrationRefusal(BaseModel):
    """Response body when scoring is blocked pending calibration (R11)."""

    judge_fingerprint: str = Field(..., description="Fingerprint that was refused.")
    reason: str = Field(
        ...,
        description=(
            "Human-readable refusal reason; e.g. 'no passing calibration exists for this "
            "fingerprint' or 'fingerprint changed since last calibration'."
        ),
    )


class TemperatureRefusal(BaseModel):
    """Response body when a judge temperature is outside the 0–0.1 lock (R12)."""

    temperature: float = Field(..., description="The rejected temperature value.")
    reason: str = Field(
        ...,
        description="Human-readable refusal reason referencing the 0–0.1 lock.",
    )
