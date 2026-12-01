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
- Hooks independently rerun the suite; a hand-faked PASS costs a full strike.

## Fast path
RED-first optional; hooks running the tests remain mandatory. At least one
regression test per bug fixed, always.
