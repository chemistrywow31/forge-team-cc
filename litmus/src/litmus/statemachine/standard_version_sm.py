"""StandardVersion lifecycle state machine (§4.1).

Pure-domain module — no DB dependency.  Guards read computed system metrics
(κ, judge P/R, sample_n); caller-asserted boolean flags are not accepted (R2).
Guard implementations for κ / judge-P/R arrive in M3; this module owns the
interface and the structural skip-prevention.
Actor/role guard (R7): the `in_review → approved_direction` transition (and
all advances out of `in_review`) requires a human Owner actor; AI/service
actors are rejected with IllegalActor.  The actor value is system-supplied
(from the API/CLI auth layer) — never a human-declared bypass flag.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass

from litmus.domain import StandardVersionState as StandardVersionState
from litmus.domain.actor import Actor, ActorKind, Role


class IllegalTransition(Exception):
    """Raised when a transition edge is absent from the §4.1 table."""


class GuardFailed(Exception):
    """Raised when a guard condition is not satisfied for a valid transition."""


class IllegalActor(Exception):
    """Raised when the supplied actor lacks the required kind/role for a transition (R7)."""


@dataclass(frozen=True)
class GuardInputs:
    """Computed system inputs for transition guards.

    All fields are optional; guards that need a specific value raise
    GuardFailed if the required field is None or below threshold.
    There is intentionally no 'guard_ok' or 'approved' field — callers
    supply measured values; the state machine decides acceptance (R2).

    replay_report_id defaults to None (fail-closed): the baselined→published
    guard raises GuardFailed unless the caller explicitly supplies a persisted
    report id.  None means no report exists yet; a UUID means it does.
    """

    kappa: float | None = None
    judge_precision: float | None = None
    judge_recall: float | None = None
    sample_n: int | None = None
    replay_report_id: uuid.UUID | None = None


# ---------------------------------------------------------------------------
# Guard functions — accept GuardInputs; raise GuardFailed on failure.
# ---------------------------------------------------------------------------


def _require_kappa_08(inputs: GuardInputs) -> None:
    """calibrating → baselined: κ must be ≥ 0.8 (§4.1 guard)."""
    if inputs.kappa is None or inputs.kappa < 0.8:
        raise GuardFailed(f"calibrating→baselined requires κ≥0.8; got κ={inputs.kappa!r}")


def _require_replay_report(inputs: GuardInputs) -> None:
    """baselined → published: a completed replay report is required (R17, DoD 4).

    A StandardVersion cannot publish until run_replay has been called and a
    ReplayReportRecord persisted for that version (system-computed, never asserted
    by a human — R2).  The caller supplies the persisted report id in
    GuardInputs.replay_report_id:
        replay_report_id=None    → no report exists yet → GuardFailed (default)
        replay_report_id=<uuid>  → report exists        → guard passes

    Guard is fail-closed: the default (None) denies unless a real report id is
    explicitly supplied (A5).
    """
    if inputs.replay_report_id is None:
        raise GuardFailed(
            "baselined→published requires a completed impact replay report (R17); "
            "call run_replay first and supply the returned report id via "
            "GuardInputs(replay_report_id=<id>)."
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
    (_S.baselined, _S.published): [_require_replay_report],
    (_S.published, _S.superseded): [],
    (_S.published, _S.retired): [],
    # return edges (§4.1 explicitly lists these)
    (_S.in_review, _S.draft): [],
    (_S.calibrating, _S.approved_direction): [],
}

# Transitions that require a human Owner actor when an actor is supplied (R7).
# AI/service actors — even with Role.owner — are rejected for these edges.
_HUMAN_OWNER_REQUIRED: frozenset[tuple[StandardVersionState, StandardVersionState]] = frozenset(
    {
        (_S.in_review, _S.approved_direction),
        (_S.in_review, _S.draft),
    }
)


def transition(
    from_state: StandardVersionState,
    to_state: StandardVersionState,
    guards: GuardInputs,
    *,
    actor: Actor | None = None,
) -> StandardVersionState:
    """Apply a state transition, enforcing the §4.1 table and guard conditions.

    Args:
        from_state: Current state of the StandardVersion.
        to_state:   Desired target state.
        guards:     Computed system inputs (κ, judge P/R, sample_n).
        actor:      Optional actor identity (system-supplied from auth layer).
                    When provided, transitions in ``_HUMAN_OWNER_REQUIRED``
                    reject any actor that is not a human Owner (R7).

    Returns:
        The new state on success.

    Raises:
        IllegalTransition: if the (from, to) edge is absent from the §4.1 table.
        GuardFailed:       if a guard condition is not satisfied.
        IllegalActor:      if the actor lacks the required kind/role for the edge.
    """
    guard_fns = _TRANSITIONS.get((from_state, to_state))
    if guard_fns is None:
        raise IllegalTransition(
            f"No transition from {from_state.value!r} to {to_state.value!r} in the §4.1 table."
        )
    for guard_fn in guard_fns:
        guard_fn(guards)
    if actor is not None and (from_state, to_state) in _HUMAN_OWNER_REQUIRED:
        if actor.kind != ActorKind.human or actor.role != Role.owner:
            raise IllegalActor(
                f"Transition {from_state.value!r}→{to_state.value!r} requires a human "
                f"Owner; got kind={actor.kind.value!r} role={actor.role.value!r}."
            )
    return to_state
