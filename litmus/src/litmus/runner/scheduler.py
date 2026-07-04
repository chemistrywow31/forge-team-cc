"""Runner scheduler: layered smoke-before-full regression planning (M4-T07, R16).

Public API
----------
plan_regression(diff) -> list[RegressionJob]
    For a small diff: emits [smoke_slice, full(requires=smoke_slice)].
    For any other diff: emits [full] with no gate dependency.

evaluate_plan(plan, smoke_result) -> list[RegressionJob]
    Applies the smoke gate: returns the subset of jobs that should be
    enqueued given the smoke slice outcome.  When smoke_result='failed',
    no 'full' jobs gated on 'smoke_slice' are enqueued (R16 short-circuit).

Requirements: R16 (§10, §5.2 layered triggering — smoke before full, cost
always visible).  Source: spec-delta.md §R16; design.md §"API surface".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RegressionJob:
    """A single job in a regression plan.

    Attributes:
        kind:     Job type — 'smoke_slice' or 'full'.
        requires: Job kind that must pass before this job is enqueued.
                  None means no dependency (unconditional dispatch).
    """

    kind: str
    requires: str | None = field(default=None)


def plan_regression(diff: dict[str, Any]) -> list[RegressionJob]:
    """Plan the regression job sequence for a given diff (R16 layered triggering).

    For a small diff (diff['size'] == 'small') the smoke slice runs first and
    the full regression is gated on smoke passing (R16 MUST).  For any other
    diff size a single unconditional full job is returned.

    Args:
        diff: Diff descriptor dict.  Must contain a 'size' key; value 'small'
              activates the layered smoke gate.

    Returns:
        Ordered list of RegressionJob objects.  The first job is always
        unconditional; subsequent jobs may carry a 'requires' dependency.
    """
    if diff.get("size") == "small":
        return [
            RegressionJob(kind="smoke_slice"),
            RegressionJob(kind="full", requires="smoke_slice"),
        ]
    return [RegressionJob(kind="full")]


def evaluate_plan(
    plan: list[RegressionJob],
    smoke_result: str,
) -> list[RegressionJob]:
    """Return the jobs that should be enqueued given the smoke slice outcome (R16).

    On smoke failure, any 'full' job gated on 'smoke_slice' is excluded
    (R16 short-circuit — full regression must not start when smoke fails).
    All other jobs (including the smoke_slice job itself) are always included.

    Args:
        plan:         Ordered job list produced by plan_regression.
        smoke_result: Outcome of the smoke slice run — 'passed' or 'failed'.

    Returns:
        Jobs to enqueue.
    """
    if smoke_result == "failed":
        return [j for j in plan if not (j.kind == "full" and j.requires == "smoke_slice")]
    return list(plan)
