"""StandardVersion lifecycle state machine (§4.1).

Pure-domain module — no DB dependency.  Guards read computed system metrics
(κ, judge P/R, sample_n); caller-asserted boolean flags are not accepted (R2).
Guard implementations for κ / judge-P/R arrive in M3; this module owns the
interface and the structural skip-prevention.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from litmus.domain import StandardVersionState as StandardVersionState


class IllegalTransition(Exception):
    """Raised when a transition edge is absent from the §4.1 table."""


class GuardFailed(Exception):
    """Raised when a guard condition is not satisfied for a valid transition."""


@dataclass(frozen=True)
class GuardInputs:
    """Computed system inputs for transition guards.

    All fields are optional; guards that need a specific value raise
    GuardFailed if the required field is None or below threshold.
    There is intentionally no 'guard_ok' or 'approved' field — callers
    supply measured values; the state machine decides acceptance (R2).
    """

    kappa: float | None = None
    judge_precision: float | None = None
    judge_recall: float | None = None
    sample_n: int | None = None


# ---------------------------------------------------------------------------
# Guard functions — accept GuardInputs; raise GuardFailed on failure.
# ---------------------------------------------------------------------------


def _require_kappa_08(inputs: GuardInputs) -> None:
    """calibrating → baselined: κ must be ≥ 0.8 (§4.1 guard)."""
    if inputs.kappa is None or inputs.kappa < 0.8:
        raise GuardFailed(
            f"calibrating→baselined requires κ≥0.8; got κ={inputs.kappa!r}"
        )


# ---------------------------------------------------------------------------
# §4.1 transition table.
# Each (from_state, to_state) key maps to a list of guard functions.
# An empty list means the edge is legal with no additional conditions.
# Any edge absent from this dict raises IllegalTransition.
# ---------------------------------------------------------------------------

_S = StandardVersionState

_TRANSITIONS: dict[
    tuple[StandardVersionState, StandardVersionState],
    list[Callable[[GuardInputs], None]],
] = {
    # forward spine
    (_S.draft, _S.in_review): [],
    (_S.in_review, _S.approved_direction): [],
    (_S.approved_direction, _S.calibrating): [],
    (_S.calibrating, _S.baselined): [_require_kappa_08],
    (_S.baselined, _S.published): [],
    (_S.published, _S.superseded): [],
    (_S.published, _S.retired): [],
    # return edges (§4.1 explicitly lists these)
    (_S.in_review, _S.draft): [],
    (_S.calibrating, _S.approved_direction): [],
}


def transition(
    from_state: StandardVersionState,
    to_state: StandardVersionState,
    guards: GuardInputs,
) -> StandardVersionState:
    """Apply a state transition, enforcing the §4.1 table and guard conditions.

    Args:
        from_state: Current state of the StandardVersion.
        to_state:   Desired target state.
        guards:     Computed system inputs (κ, judge P/R, sample_n).

    Returns:
        The new state on success.

    Raises:
        IllegalTransition: if the (from, to) edge is absent from the §4.1 table.
        GuardFailed:       if a guard condition is not satisfied.
    """
    guard_fns = _TRANSITIONS.get((from_state, to_state))
    if guard_fns is None:
        raise IllegalTransition(
            f"No transition from {from_state.value!r} to {to_state.value!r} "
            "in the §4.1 table."
        )
    for guard_fn in guard_fns:
        guard_fn(guards)
    return to_state
