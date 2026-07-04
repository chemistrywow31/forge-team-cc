"""RED tests for the ChangeSet state machine — M4-T03r.

TC-021 (R3): non_negotiable regression → terminal ``failed``; structural table
             asserts no outgoing edge from ``failed`` (transition-table introspection,
             not just behavioral rejection — per dispatch constraint).
TC-023 (R4): ``degraded→approved`` is unreachable without the ``dual_sign`` predicate;
             single signer cannot approve a degraded ChangeSet.

Expected failure until M4-T03 implements
``src/litmus/statemachine/changeset_sm.py``.  Correct failure reason:
  ModuleNotFoundError: No module named 'litmus.statemachine.changeset_sm'
"""
from __future__ import annotations

import pytest

from litmus.statemachine.changeset_sm import (
    TRANSITIONS,
    ChangeSetGuards,
    ChangeSetState,
    GuardFailed,
    IllegalTransition,
    RegressionResult,
    classify,
    transition,
)


# ---------------------------------------------------------------------------
# TC-021 (R3) — non_negotiable failure is terminal with no approve edge
# ---------------------------------------------------------------------------


class TestNonNegotiableTerminalFailed:
    """TC-021: R3 — a non_negotiable regression ends in terminal ``failed``.

    Covers both:
    - Behavioral: ``classify()`` returns ``failed`` and no transition exits it.
    - Structural (dispatch mandate): the TRANSITIONS table itself contains no
      outgoing edge from ``failed`` — the guarantee is a data-structural
      absence, not a runtime guard that could be bypassed.
    """

    def test_non_negotiable_regression_classifies_to_failed(self) -> None:
        """classify() with a non_negotiable dimension regressed returns ``failed``."""
        result = RegressionResult(
            non_negotiable_regressions=1,
            general_regressions=0,
        )
        assert classify(result) == ChangeSetState.failed

    def test_non_negotiable_with_general_still_classifies_to_failed(self) -> None:
        """non_negotiable regression dominates: mixed result is still ``failed``."""
        result = RegressionResult(
            non_negotiable_regressions=2,
            general_regressions=3,
        )
        assert classify(result) == ChangeSetState.failed

    def test_non_negotiable_regression_never_classifies_to_degraded(self) -> None:
        """classify() with non_negotiable regressions MUST NOT return ``degraded``."""
        result = RegressionResult(
            non_negotiable_regressions=1,
            general_regressions=1,
        )
        assert classify(result) != ChangeSetState.degraded

    # ── Structural table-introspection assertions (TC-M4-03b / dispatch mandate) ──

    def test_failed_state_has_no_outgoing_edges_structural(self) -> None:
        """STRUCTURAL: TRANSITIONS contains zero edges whose source is ``failed``.

        This is the non-override guarantee for R3: it is impossible to reach any
        state from ``failed`` because no such edge exists in the transition data.
        The absence is asserted by inspecting the table, not by probing runtime
        rejection — a behavioral guard could be gated away; a missing table entry
        cannot be.
        """
        outgoing_from_failed = [
            (frm, to)
            for (frm, to) in TRANSITIONS
            if frm == ChangeSetState.failed
        ]
        assert outgoing_from_failed == [], (
            f"Expected zero outgoing edges from `failed`; found: {outgoing_from_failed}"
        )

    def test_failed_to_approved_absent_from_transition_table(self) -> None:
        """STRUCTURAL: the (failed, approved) key is absent from TRANSITIONS.

        Belt-and-suspenders check on the specific disallowed edge (R3 §4.2).
        """
        assert (ChangeSetState.failed, ChangeSetState.approved) not in TRANSITIONS, (
            "R3 violated: TRANSITIONS must not contain a failed→approved edge"
        )

    def test_transition_from_failed_raises_illegal_transition(self) -> None:
        """Behavioral: attempting any transition away from ``failed`` raises
        IllegalTransition for every possible target state.
        """
        guards = ChangeSetGuards(dual_sign=True, engineer_confirm=True)
        for target in ChangeSetState:
            if target == ChangeSetState.failed:
                continue
            with pytest.raises(IllegalTransition):
                transition(ChangeSetState.failed, target, guards)

    # ── Positive classification paths (surrounding context) ──

    def test_no_regressions_classifies_to_passed(self) -> None:
        """Zero regressions → ``passed`` (not failed, not degraded)."""
        result = RegressionResult(
            non_negotiable_regressions=0,
            general_regressions=0,
        )
        assert classify(result) == ChangeSetState.passed

    def test_general_only_regressions_classify_to_degraded(self) -> None:
        """Only general-dimension regressions → ``degraded`` (not failed)."""
        result = RegressionResult(
            non_negotiable_regressions=0,
            general_regressions=2,
        )
        assert classify(result) == ChangeSetState.degraded


# ---------------------------------------------------------------------------
# TC-023 (R4) — degraded→approved requires dual-sign predicate
# ---------------------------------------------------------------------------


class TestDegradedDualSignGuard:
    """TC-023: R4 — single-signer cannot approve a degraded ChangeSet.

    The ``degraded→approved`` edge exists in TRANSITIONS (it is not missing),
    but it is gated by a ``dual_sign`` predicate.  Without it the transition
    raises GuardFailed regardless of other guards.
    """

    def test_single_signer_cannot_approve_degraded_changeset(self) -> None:
        """Given degraded ChangeSet and only one signer (dual_sign=False),
        When transition to approved is attempted, Then GuardFailed is raised.
        """
        guards = ChangeSetGuards(dual_sign=False)
        with pytest.raises(GuardFailed):
            transition(ChangeSetState.degraded, ChangeSetState.approved, guards)

    def test_no_signer_cannot_approve_degraded_changeset(self) -> None:
        """Even with default (no) guards, degraded→approved is refused."""
        with pytest.raises(GuardFailed):
            transition(
                ChangeSetState.degraded,
                ChangeSetState.approved,
                ChangeSetGuards(),
            )

    def test_degraded_to_approved_edge_exists_in_table_structural(self) -> None:
        """Structural: the (degraded, approved) edge IS present in TRANSITIONS.

        The edge is not simply missing — it is present but guarded (R4).
        Absence would mean the system silently drops dual-sign overrides
        rather than enforcing the guard.
        """
        assert (ChangeSetState.degraded, ChangeSetState.approved) in TRANSITIONS, (
            "R4 requires a degraded→approved edge; it should be present but guarded"
        )

    def test_passed_to_approved_requires_engineer_confirm(self) -> None:
        """Given passed ChangeSet without engineer confirmation,
        When transition to approved is attempted, Then GuardFailed is raised.
        """
        guards = ChangeSetGuards(engineer_confirm=False)
        with pytest.raises(GuardFailed):
            transition(ChangeSetState.passed, ChangeSetState.approved, guards)

    def test_approved_to_applied_is_legal(self) -> None:
        """Structural: approved→applied edge exists (smoke-test the terminal path)."""
        assert (ChangeSetState.approved, ChangeSetState.applied) in TRANSITIONS
