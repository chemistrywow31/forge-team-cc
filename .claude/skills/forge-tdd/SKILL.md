---
name: forge-tdd
description: RED-GREEN-REFACTOR discipline with anti-reward-hacking rules. Use during build-phase implementation (standard/large lanes).
---
# TDD loop (scale-gated: standard/large lanes)

## Loop per task
RED    standard lane: you (implementer) WRITE the minimal failing test
       for the task's TC ids, then run it. large lane: test-engineer
       wrote it; RUN it first. Either way it must fail for the expected
       reason (assertion, not import error). Already passing? STOP ->
       DONE_WITH_CONCERNS.
GREEN  smallest change that passes. Resist improving neighbors — note
       them for the retro instead.
CHECK  run the task's full <verify> (tests + lint + typecheck). Record
       the actual output tail in the phase worklog.
REFACTOR (only if GREEN) tidy names/dedupe within task file scope; rerun
       verify; separate commit `refactor({scope}): ... (T{n})` or skip.
COMMIT one atomic commit per task, its tests included.

## Anti-reward-hacking (absolute)
- Never edit pre-existing test expectations, delete tests, weaken
  assertions, add skips, or widen tolerances to get green — your own
  RED test counts as pre-existing once GREEN work starts. Test looks
  wrong -> report it, spec-analyst arbitrates.
- Never special-case code to the test's literal inputs ("if x == 42").
  The scenario is the contract, not the fixture.
- Never write a test that asserts what the code happens to do instead of
  what the scenario requires — the reviewer's test-honesty pass checks
  exactly this.
- Hooks independently rerun the suite; a hand-faked PASS will be caught
  and costs a full strike.

## Quick lane
RED-first optional; external oracle (hooks run tests) still mandatory.
Write at least one regression test per bug fixed, always.
