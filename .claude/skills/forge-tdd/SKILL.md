---
name: forge-tdd
description: High-signal testing discipline — focus on high-risk severe issues and main flows, pragmatic RED-first, anti-reward-hacking, and NOT_RUN honesty.
---
# Focused testing discipline

## What to test (priority order)
1. **High-risk severe issues**: main flow broken, data corruption/loss, security/auth/PII/
   path-safety leak, breaks `main`.
2. **Main flows**: happy path + primary failure paths (invalid input, error propagation,
   permission denial, rollback/cleanup).
3. **Skip** speculative edge-case matrices, exhaustive permutation grids, and internal
   implementation-detail assertions.

## Workflow per task
- **Bug fixes & high-risk invariants**: RED first — write the minimal failing regression or
  invariant test, confirm it fails for the right reason, then apply the smallest fix to pass.
- **Routine features, wiring, and refactors**: write focused tests alongside the code.
- **Verify**: run the task's fast targeted `<verify>` command and cite the actual output
  tail. If any check cannot run in this session, report it explicitly as **`NOT_RUN`** with
  reason — never imply a pass.
- **Commit**: one atomic commit per task (tests included).

## Anti-reward-hacking (absolute)
- Never weaken assertions, delete tests, add skips, or widen tolerances to reach green.
  If a pre-existing test is invalidated by a confirmed spec change, state why explicitly.
- Never hardcode literal test fixtures (`if x == 42`) — satisfy the behavior, not the input.
- Assert observable behavior, never private internals.
