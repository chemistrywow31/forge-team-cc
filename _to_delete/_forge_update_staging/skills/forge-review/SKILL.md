---
name: forge-review
description: Trigger-gated diff-vs-spec review — two-section verdict (compliance / quality), Fix-First triage, severity rubric.
---
# Review protocol

## When review runs
standard: only when a trigger fired — auth/authz, secrets, security boundary,
money/irreversible data, migration, public API compat, concurrency, infra/CI,
production impact, failed-oracle recovery (conductor may add one with a written
reason). high-risk: always, and also re-audit the plan against the forge-plan-tasks
self-check list.

## Scope
The DIFF against spec-delta + plan. Unchanged code: read for context, never
re-litigate (file an instinct candidate instead).

## Section A — spec compliance (stop-the-line first)
1. Requirement fidelity: walk R-ids; is each scenario's observable behavior actually
   produced? Cite file:line as proof.
2. Scope: hunks not traceable to any task = flag (drift or smuggled work).

## Section B — quality
3. Correctness beyond oracles: error paths, concurrency/races, resource leaks,
   injection/XSS, secrets, authz gaps, N+1, unbounded growth.
4. Test honesty: tests assert the scenario's behavior, not implementation internals;
   no weakened assertions vs registry expectations. Scrutinize hardest — the
   implementer authored its own tests.

## Severity
high = wrong/unsafe behavior a user or attacker can trigger ·
med = correct today, breaks under load/edge/change · low = clarity/convention
(→ MECHANICAL list, never blocks).

## Triage & verdict
MECHANICAL (formatter/rename/dead import) → batch-fix list. JUDGMENT → findings with
file:line + fix direction. SHIP (no high/med) | NEEDS_WORK (fixable high/med) |
BLOCKED (spec conflict or unreviewable). Report what you VERIFIED; mark uncertain
findings (uncertain) — never suppress, never inflate.
