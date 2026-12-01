---
name: forge-tdd
description: RED-GREEN-REFACTOR discipline with anti-reward-hacking rules. Use during build on standard/high-risk work.
---
# TDD loop

## Per task
RED    Write the minimal failing test for the task's TC ids, then run it. It must
       fail for the expected reason (assertion, not import error). Already passing?
       STOP → DONE_WITH_CONCERNS (test wrong, or work already done).
GREEN  Smallest change that passes. Resist improving neighbors — note them for retro.
CHECK  Run the task's full <verify>; record the actual output tail in the worklog.
REFACTOR (only if GREEN) tidy within task file scope; rerun verify; separate
       `refactor({scope}): ... (T{n})` commit or skip.
COMMIT One atomic commit per task, tests included.

## Anti-reward-hacking (absolute)
- Never edit pre-existing test expectations, delete tests, weaken assertions, add
  skips, or widen tolerances to get green — your own RED test counts as pre-existing
  once GREEN work starts. Test looks wrong → report it; spec-analyst arbitrates.
- Never special-case code to the test's literal inputs ("if x == 42"). The scenario
  is the contract, not the fixture.
- Never write a test that asserts what the code happens to do instead of what the
  scenario requires — the reviewer's test-honesty pass checks exactly this.
- Stop independently reruns the active change's verified.list when applicable;
  missing lists and recursion skips are not test passes. A hand-faked PASS costs
  a full strike. The conductor runs and records final checks before archive.

## Fast path
RED-first optional; at least one regression test per bug fixed, always. The
conductor selects and runs the relevant tests/typecheck/lint/build checks, stores
commands, exit results, and output tails under `.worklog/{yyyymm}/{change}/`, and
links that evidence from the wall-clock line. A fast run need not create HANDOFF
or verified.list; without that list, Stop provides no independent test result.
