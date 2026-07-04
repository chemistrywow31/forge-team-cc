# Decisions — litmus-impl-plan / phase-4-build

## D-B1 — Test-edit sign-off marker: per-occurrence conductor issuance, plan citation required
When an approved plan bundles a NEW skeleton/structural test into an implementer task, the
commit-msg guard blocks the commit by design. Ruling: the conductor issues
`.forge/state/.test-edit-approved` citing the exact plan task as sign-off basis, the agent
commits (marker unstaged), the conductor revokes immediately after. Alternatives rejected:
(a) agent self-issue — collapses the guard (M1-T01 showed it); (b) splitting every skeleton test
into a test-engineer task — doubles dispatches for scaffold-grade tests the plan-checker already
approved as bundled. Traces: findings B-5; references (plan files, hook source).

## D-B2 — Broken/mismatched verify lines never enter verified.list; plan is fixed first
When a plan's verify path diverges from authored reality, the implementer withholds the append,
the task-planner corrects the plan (specs-win), and the closure commit records the corrected
line. Alternative rejected: append-then-fix — poisons the cumulative stop-gate for every
subsequent stop. Traces: findings B-4; progress-management §2.

## D-B3 — M1 exit accepted with documented S5 deferral
M1 exit line "docker compose up brings api+worker+pg" is satisfied as: compose config valid +
postgres service verified up/down; api/worker service arms defer to M2 (approved seam S5: worker
CMD finalized in M2). Alternative rejected: blocking M1 on full-stack compose — contradicts the
plan-checker-approved staging and Q1 ruling. Traces: findings B-7; P3.1b seam S5; roadmap M1 exit.
