---
name: forge-check-plan
description: 8-dimension adversarial plan review with mandatory evidence lines. Use when reviewing any plan before the human plan gate.
---
# Plan checking

## The 8 dimensions
1 verify-completeness — read EVERY <verify>; runnable? produces pass/fail?
2 context-budget — Σ(task est) ≤50% usable ctx; no task >5 files.
3 path-exactness — spot-check ≥3 paths via glob/read; cite what you saw.
4 spec-coverage — map every R-id -> tasks; list orphan requirements.
5 dependency-order — topological; wave=1; no forward references.
6 scope-discipline — no gold-plating; every task traces to an R-id.
7 rollback-safety — one concern per task; commits independently
  revertable.
8 test-first-pairing — (medium/large) every impl task has its RED task.

## Verdict format (verbatim, no deviation)
VERDICT: PASS | REJECT
DIMENSIONS: 1:PASS 2:FAIL 3:PASS 4:PASS 5:PASS 6:FAIL 7:PASS 8:PASS
EVIDENCE:
- dim2: plan-01 T3 lists 9 files (plan-01.md:41)
- dim3: src/api/rate.go exists, verified via read
FIXES REQUIRED: (REJECT only; ≤5 numbered concrete fixes)

## Rules
- Evidence line per dimension, pass or fail. Approval without evidence is
  invalid output.
- Max 3 rejection rounds; then DONE_WITH_CONCERNS -> human gate decides.
- You check; you never rewrite. Fixes name WHAT, planner decides HOW.
