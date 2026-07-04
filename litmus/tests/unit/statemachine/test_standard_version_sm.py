"""RED tests for the StandardVersion state machine — M1-T03r.

TC-003 (R2): Illegal skip (approved_direction → published) raises IllegalTransition;
             state is unchanged.
TC-004 (R2): calibrating → baselined with κ=0.7 is blocked by the guard (κ<0.8
             threshold); state stays calibrating.

Additional behavioural coverage required by M1-T03r plan (steps 1 & 4):
- All §4.1 legal transitions are accepted (parametrized positive path).
- Guard function reads computed κ/judge-P-R/sample-n inputs, never a caller-passed
  boolean flag.

All tests are expected to FAIL until M1-T03 implements
src/litmus/statemachine/standard_version_sm.py.  The correct failure reason is:
  ModuleNotFoundError: No module named 'litmus.statemachine'
"""
from __future__ import annotations

import pytest

from litmus.statemachine.standard_version_sm import (
    GuardInputs,
    IllegalTransition,
    StandardVersionState,
    transition,
)

# ---------------------------------------------------------------------------
# §4.1 canonical transition table (source-spec, plan context).
# Each tuple: (from_state, to_state, guard_inputs)
# Return edges and the published→superseded auto-transition are included.
# ---------------------------------------------------------------------------
_LEGAL: list[tuple[StandardVersionState, StandardVersionState, GuardInputs]] = [
    # forward spine
    (StandardVersionState.draft, StandardVersionState.in_review, GuardInputs()),
    (StandardVersionState.in_review, StandardVersionState.approved_direction, GuardInputs()),
    (StandardVersionState.approved_direction, StandardVersionState.calibrating, GuardInputs()),
    # guarded: κ must be ≥0.8
    (
        StandardVersionState.calibrating,
        StandardVersionState.baselined,
        GuardInputs(kappa=0.85, judge_precision=0.9, judge_recall=0.9, sample_n=150),
    ),
    (StandardVersionState.baselined, StandardVersionState.published, GuardInputs()),
    (StandardVersionState.published, StandardVersionState.superseded, GuardInputs()),
    (StandardVersionState.published, StandardVersionState.retired, GuardInputs()),
    # return edges (§4.1 explicitly lists these)
    (StandardVersionState.in_review, StandardVersionState.draft, GuardInputs()),
    (StandardVersionState.calibrating, StandardVersionState.approved_direction, GuardInputs()),
]

_ILLEGAL_SKIPS: list[tuple[StandardVersionState, StandardVersionState]] = [
    # The scenario the spec calls out explicitly
    (StandardVersionState.approved_direction, StandardVersionState.published),
    # Additional obvious skips
    (StandardVersionState.draft, StandardVersionState.calibrating),
    (StandardVersionState.draft, StandardVersionState.published),
    (StandardVersionState.in_review, StandardVersionState.baselined),
    (StandardVersionState.calibrating, StandardVersionState.published),
]


# ---------------------------------------------------------------------------
# TC-003 (R2): illegal skip — approved_direction → published
# ---------------------------------------------------------------------------


def test_illegal_transition_approved_direction_to_published() -> None:
    """TC-003: skipping states is rejected; state must be unchanged after rejection."""
    with pytest.raises(IllegalTransition):
        transition(
            StandardVersionState.approved_direction,
            StandardVersionState.published,
            GuardInputs(),
        )


def test_illegal_transition_leaves_state_unchanged() -> None:
    """TC-003 (state-unchanged assertion): the attempted skip must not mutate state.

    `transition` is a pure function — it either returns the new state or raises.
    After an IllegalTransition exception the caller's state variable is unchanged
    because no assignment happened.  We verify this by asserting the exception is
    raised before any return value is produced.
    """
    current = StandardVersionState.approved_direction
    try:
        result = transition(current, StandardVersionState.published, GuardInputs())
        # If we reach here the transition was (wrongly) accepted — fail explicitly.
        raise AssertionError(
            f"Expected IllegalTransition but transition returned {result!r}"
        )
    except IllegalTransition:
        # Correct: the exception was raised; `current` is unchanged.
        assert current == StandardVersionState.approved_direction


# ---------------------------------------------------------------------------
# TC-004 (R2): κ<0.8 blocks calibrating → baselined
# ---------------------------------------------------------------------------


def test_kappa_guard_blocks_baselined() -> None:
    """TC-004: calibrating → baselined with κ=0.7 must be blocked (threshold is 0.8)."""
    with pytest.raises(Exception):  # IllegalTransition or a dedicated GuardFailed
        transition(
            StandardVersionState.calibrating,
            StandardVersionState.baselined,
            GuardInputs(kappa=0.7, judge_precision=0.9, judge_recall=0.9, sample_n=150),
        )


def test_kappa_guard_passes_at_threshold() -> None:
    """TC-004 (positive): calibrating → baselined with κ=0.8 must be accepted."""
    result = transition(
        StandardVersionState.calibrating,
        StandardVersionState.baselined,
        GuardInputs(kappa=0.8, judge_precision=0.9, judge_recall=0.9, sample_n=150),
    )
    assert result == StandardVersionState.baselined


def test_kappa_guard_passes_above_threshold() -> None:
    """TC-004 (positive, κ > 0.8): κ=0.85 is clearly above threshold — must succeed."""
    result = transition(
        StandardVersionState.calibrating,
        StandardVersionState.baselined,
        GuardInputs(kappa=0.85, judge_precision=0.9, judge_recall=0.9, sample_n=150),
    )
    assert result == StandardVersionState.baselined


# ---------------------------------------------------------------------------
# Plan step 1: full legal-transition set must be accepted (parametrized)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("from_state,to_state,guards", _LEGAL)
def test_legal_transition_is_accepted(
    from_state: StandardVersionState,
    to_state: StandardVersionState,
    guards: GuardInputs,
) -> None:
    """Every §4.1 legal edge must return the target state without raising."""
    result = transition(from_state, to_state, guards)
    assert result == to_state


# ---------------------------------------------------------------------------
# Additional illegal-skip coverage (plan step 2 generalisation)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("from_state,to_state", _ILLEGAL_SKIPS)
def test_illegal_skips_raise(
    from_state: StandardVersionState,
    to_state: StandardVersionState,
) -> None:
    """Any edge absent from the §4.1 table must raise IllegalTransition."""
    with pytest.raises(IllegalTransition):
        transition(from_state, to_state, GuardInputs())


# ---------------------------------------------------------------------------
# Plan step 4: guard reads computed inputs, never a bare human boolean flag
# ---------------------------------------------------------------------------


def test_guard_inputs_are_computed_values_not_boolean_flag() -> None:
    """The GuardInputs type must carry computed metrics (kappa, precision, recall,
    sample_n), not a caller-asserted boolean like guard_ok=True.

    This verifies the API contract: callers supply measured values; the state
    machine decides acceptance — human actors cannot short-circuit the guard.
    """
    guards = GuardInputs(kappa=0.85, judge_precision=0.9, judge_recall=0.9, sample_n=150)

    # GuardInputs must have kappa, judge_precision, judge_recall, sample_n fields.
    assert hasattr(guards, "kappa"), "GuardInputs must expose computed kappa field"
    assert hasattr(guards, "judge_precision"), "GuardInputs must expose judge_precision"
    assert hasattr(guards, "judge_recall"), "GuardInputs must expose judge_recall"
    assert hasattr(guards, "sample_n"), "GuardInputs must expose sample_n"

    # GuardInputs must NOT have a boolean override field.
    assert not hasattr(guards, "guard_ok"), "GuardInputs must not accept a human guard_ok flag"
    assert not hasattr(guards, "approved"), "GuardInputs must not accept a human 'approved' flag"
