---
name: forge-review
description: Diff-vs-spec review protocol with Fix-First triage and severity rubric. Use for any code review.
---
# Review protocol

## Scope
Review the DIFF against spec-delta + plan. Unchanged code: read for
context, never re-litigate (file an instinct candidate instead).

## Pass order (stop-the-line items first)
1 Requirement fidelity — walk R-ids; is each scenario's observable
  behavior actually produced? Cite file:line as proof.
2 Scope check — hunks not traceable to any task = flag (drift or
  smuggled work).
3 Correctness beyond oracles — error paths, concurrency/races, resource
  leaks, injection/XSS, secrets, authz gaps, N+1, unbounded growth.
4 Test honesty — tests assert spec behavior (not implementation
  internals); no weakened assertions vs registry expectations.

## Severity rubric
high = wrong/unsafe behavior a user or attacker can trigger
med  = correct today, breaks under load/edge/change (leak, race, missing
       error path)
low  = clarity/convention (goes to Fix-First MECHANICAL list, never
       blocks)

## Fix-First triage
MECHANICAL (auto-fixable: format, rename, dead import, typo) -> list for
batch fix. JUDGMENT (design/correctness) -> findings with file:line +
fix direction. Verdict: SHIP (no high/med) | NEEDS_WORK (fixable
high/med) | BLOCKED (spec conflict or unreviewable diff).

## Honesty note
You are a model-judged gate (ADR-007): report what you VERIFIED, not what
you assume. "EVIDENCE: read src/x.go:100-140, traced handler path" beats
a confident adjective. Findings you are unsure of: mark (uncertain) —
do not suppress, do not inflate.
