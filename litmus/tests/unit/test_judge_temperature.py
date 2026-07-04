"""TC-M3-06: judge temperature lock 0–0.1 (R12).

RED state: ModuleNotFoundError at collection — litmus.judge.calibration does
not exist yet (the judge/ package is created in M3-T02).

Right failure reason per the plan: ModuleNotFoundError: No module named
'litmus.judge' — not a typo or assertion error.

Requirements:
  R12 (spec-delta.md): The system MUST reject or clamp any judge invocation
      with temperature outside 0–0.1.  (§5.2)

Design: design.md: src/litmus/judge/calibration.py (M3-T02) —
        calibration.py: assert_temperature(t) refuses t outside [0.0, 0.1].
Milestone: M3 (plan/m3-goldenset-judge.md task M3-T02r).
"""

from __future__ import annotations

import pytest

# ----- This import FAILS until M3-T02 creates src/litmus/judge/calibration.py -----
from litmus.judge.calibration import assert_temperature  # noqa: E402


# ---------------------------------------------------------------------------
# TC-M3-06: temperature outside [0.0, 0.1] refused; inside accepted (R12)
# ---------------------------------------------------------------------------


def test_temperature_outside_lock_refused() -> None:
    """TC-M3-06 — temperature 0.5 is refused; temperature 0.05 is accepted (R12).

    Given:  a judge invocation configured at temperature 0.5
    When:   assert_temperature(0.5) is called
    Then:   an exception is raised (temperature outside the 0–0.1 lock)

    Given:  a judge invocation configured at temperature 0.05
    When:   assert_temperature(0.05) is called
    Then:   no exception is raised (within the 0–0.1 window)

    R12 (spec-delta.md): "The system MUST reject or clamp any judge invocation
    with temperature outside 0–0.1."

    Boundary coverage:
      - 0.5  → outside (above upper bound)   → refused
      - 0.05 → inside [0.0, 0.1]             → accepted
      - 0.0  → lower bound (valid edge)       → accepted
      - 0.1  → upper bound (valid edge)       → accepted
      - -0.1 → below lower bound              → refused
    """
    # --- refusal path: temperature above the 0.1 ceiling ---
    with pytest.raises((ValueError, Exception)) as exc_info:
        assert_temperature(0.5)

    msg = str(exc_info.value).lower()
    assert (
        "temperature" in msg
        or "0.1" in msg
        or "lock" in msg
        or "outside" in msg
        or "range" in msg
    ), (
        "Exception message must mention temperature or the 0–0.1 range; "
        f"got: {exc_info.value!r}"
    )

    # --- refusal path: temperature below the 0.0 floor ---
    with pytest.raises((ValueError, Exception)):
        assert_temperature(-0.1)

    # --- acceptance path: temperature inside the lock window ---
    assert_temperature(0.05)  # must NOT raise
    assert_temperature(0.0)   # lower-bound edge — must NOT raise
    assert_temperature(0.1)   # upper-bound edge — must NOT raise
