"""ChangeSet lifecycle state machine (§4.2).

Pure-domain module — no DB dependency.

Structural non-negotiables (R3, R4):
- ``failed`` is a terminal state with NO outgoing edges in TRANSITIONS.
  The guarantee is data-structural (a missing table entry), not a runtime
  guard that could be bypassed by a flag.
- ``degraded → approved`` exists in TRANSITIONS but is gated by the
  ``dual_sign`` predicate (R4).  A single signer cannot approve a
  degraded ChangeSet regardless of other guards.
"""
from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field


class IllegalTransition(Exception):
    """Raised when a transition edge is absent from the §4.2 table."""


class GuardFailed(Exception):
    """Raised when a guard condition is not satisfied for a valid transition."""


class ChangeSetState(enum.Enum):
    """§4.2 lifecycle states for a ChangeSet."""

    opened = "opened"
    regression_running = "regression_running"
    passed = "passed"
    failed = "failed"
    degraded = "degraded"
    approved = "approved"
    applied = "applied"


@dataclass(frozen=True)
class RegressionResult:
    """Summary of a regression run used to classify a ChangeSet.

    Args:
        non_negotiable_regressions: count of non_negotiable-dimension regressions.
        general_regressions:        count of general-dimension regressions.
    """

    non_negotiable_regressions: int = 0
    general_regressions: int = 0


@dataclass(frozen=True)
class ChangeSetGuards:
    """Boolean approval flags supplied by the API/CLI auth layer.

    Both fields default to ``False``; callers must explicitly confirm.

    Args:
        dual_sign:        True when two independent signers have committed
                          approval for a degraded ChangeSet (R4).
        engineer_confirm: True when the responsible engineer has confirmed
                          approval for a passed ChangeSet.
    """

    dual_sign: bool = field(default=False)
    engineer_confirm: bool = field(default=False)


# ---------------------------------------------------------------------------
# Guard functions — accept ChangeSetGuards; raise GuardFailed on failure.
# ---------------------------------------------------------------------------


def _require_dual_sign(guards: ChangeSetGuards) -> None:
    """degraded → approved: dual-sign required (R4)."""
    if not guards.dual_sign:
        raise GuardFailed(
            "degraded→approved requires dual_sign=True; only one signer present (R4)."
        )


def _require_engineer_confirm(guards: ChangeSetGuards) -> None:
    """passed → approved: engineer confirmation required."""
    if not guards.engineer_confirm:
        raise GuardFailed(
            "passed→approved requires engineer_confirm=True."
        )


# ---------------------------------------------------------------------------
# §4.2 transition table.
# Each (from_state, to_state) key maps to a list of guard functions.
# An empty list means the edge is legal with no additional conditions.
# Any edge absent from this dict raises IllegalTransition.
#
# STRUCTURAL GUARANTEE (R3): ``failed`` has ZERO entries as a source key.
# This is intentional — it is the non-override guarantee, not a runtime
# guard.  Do not add any (failed, *) entry.
# ---------------------------------------------------------------------------

_CS = ChangeSetState

TRANSITIONS: dict[
    tuple[ChangeSetState, ChangeSetState],
    list[Callable[[ChangeSetGuards], None]],
] = {
    # regression lifecycle spine
    (_CS.opened, _CS.regression_running): [],
    (_CS.regression_running, _CS.passed): [],
    (_CS.regression_running, _CS.failed): [],
    (_CS.regression_running, _CS.degraded): [],
    # approval paths (guarded)
    (_CS.passed, _CS.approved): [_require_engineer_confirm],
    (_CS.degraded, _CS.approved): [_require_dual_sign],  # R4 — dual-sign gated
    # terminal forward edge
    (_CS.approved, _CS.applied): [],
    # NOTE: ``failed`` intentionally has NO outgoing edges (R3 structural).
}


# ---------------------------------------------------------------------------
# classify — maps a RegressionResult to the post-regression ChangeSetState.
# ---------------------------------------------------------------------------


def classify(result: RegressionResult) -> ChangeSetState:
    """Classify a regression result into the appropriate ChangeSet state.

    Priority order (R3 dominates):
    1. Any non_negotiable regression → ``failed`` (terminal, no override).
    2. Only general regressions → ``degraded`` (dual-sign override path).
    3. No regressions → ``passed``.

    Args:
        result: The regression summary.

    Returns:
        The target ChangeSetState after regression completes.
    """
    if result.non_negotiable_regressions > 0:
        return ChangeSetState.failed
    if result.general_regressions > 0:
        return ChangeSetState.degraded
    return ChangeSetState.passed


# ---------------------------------------------------------------------------
# transition — enforces the §4.2 table and guard conditions.
# ---------------------------------------------------------------------------


def transition(
    from_state: ChangeSetState,
    to_state: ChangeSetState,
    guards: ChangeSetGuards,
) -> ChangeSetState:
    """Apply a state transition, enforcing the §4.2 table and guard conditions.

    Args:
        from_state: Current state of the ChangeSet.
        to_state:   Desired target state.
        guards:     Approval flags supplied by the auth layer.

    Returns:
        The new state on success.

    Raises:
        IllegalTransition: if the (from, to) edge is absent from the §4.2 table.
        GuardFailed:       if a guard condition is not satisfied.
    """
    guard_fns = TRANSITIONS.get((from_state, to_state))
    if guard_fns is None:
        raise IllegalTransition(
            f"No transition from {from_state.value!r} to {to_state.value!r} "
            "in the §4.2 table."
        )
    for guard_fn in guard_fns:
        guard_fn(guards)
    return to_state
