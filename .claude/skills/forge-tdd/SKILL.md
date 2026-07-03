---
name: forge-tdd
description: RED-GREEN-REFACTOR discipline for medium/large tasks, with anti-reward-hacking rules. Use during build-phase implementation.
---
# TDD loop (scale-gated: medium/large lanes)

## Loop per task
RED    test-engineer wrote it; you (implementer) RUN it first. Must fail
       for the expected reason (assertion, not import error). Already
       passing? STOP -> DONE_WITH_CONCERNS.
GREEN  smallest change that passes. Resist improving neighbors — note
       them for the retro instead.
CHECK  run the task's full <verify> (tests + lint + typecheck). Paste
       actual output tail into worklog.
REFACTOR (only if GREEN) tidy names/dedupe within task file scope; rerun
       verify; separate commit `refactor({scope}): ... (T{n})` or skip.

## Anti-reward-hacking (absolute)
- Never edit test expectations, delete tests, weaken assertions, add
  skips, or widen tolerances to get green. Test looks wrong -> report it,
  spec-analyst arbitrates.
- Never special-case code to the test's literal inputs ("if x == 42").
  The scenario is the contract, not the fixture.
- Hooks independently rerun the suite; a hand-faked PASS will be caught
  and costs a full strike.

## Micro/small lanes
RED-first optional; external oracle (hooks run tests) still mandatory.
Write at least one regression test per bug fixed, always.
