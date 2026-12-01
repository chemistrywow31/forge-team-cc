---
name: Execution Contract
description: Forge EC-1..EC-5 clauses mapping the status contract, escalation ladder, gate typing, precedence, and context economy
---

# Execution Contract

## Applicability

- Applies to: the conductor and every dispatched subagent. Cite clauses by number when resolving disputes, e.g. "per EC-2".
- The full contract lives here for the conductor; subagents carry the same rules verbatim inside their bodies (the embedded micro-protocol).

## Rule Content

### EC-1 — Status Contract (Reporting)

Every reply ends with exactly one status: `DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`. The reply stays at or under 500 characters plus that line (verdict agents — plan-checker, code-reviewer — 1500); all detail goes to worklog or artifact files, referenced by path. Never paste file bodies or raw command output. `DONE` requires cited evidence (a file path or the command output that proves the claim); a `DONE` with no evidence is invalid. The conductor never summarizes a `DONE_WITH_CONCERNS` as `DONE`.

### EC-2 — Escalation Ladder

Coders run at sonnet: a task that fails its oracle gets one changed-approach retry, never a rerun of the same approach. The third consecutive failure on one problem (three distinct hypotheses) routes to the debugger. A debugger that exhausts its hypotheses, or any failure surviving three distinct attempts, stops the lane and reports BLOCKED with the four-part report (symptom / hypotheses tried with evidence / current state incl. commit hash / user options). Opus review (code-reviewer) and the human gate sit above the ladder; `/gate cloud` is never triggered automatically — only a human `/gate` response invokes it. Every escalation carries the full failure trace; escalating without it is a violation. Log each escalation with its reason to `.forge/knowledge/wall-clock.md`.

### EC-3 — Verification (Gate Typing)

External oracles — tests, typecheck, lint, build, and human gates — are the only error-resetting gates. Model-judged verdicts (plan-checker, code-reviewer, spec self-checks) add value but never stand alone on a standard/large handoff; every such handoff keeps at least one external oracle. Producers never accept their own work: the implementer never self-ships (its diff goes to code-reviewer and the ship gate), the code-reviewer reviews the diff against spec, and human gates decide ship/hold. On the standard lane the implementer authors its own RED tests; test honesty is enforced by the anti-reward-hacking rules (forge-tdd), the code-reviewer's test-honesty pass, and the ship gate. Never claim a command passed without running it in this session.

### EC-4 — Precedence Order

When two instructions conflict, cite this order (identical to CLAUDE.md); do not resolve by judgment:
1. Safety: `settings.json` deny rules + hook blocks (external oracles)
2. This team's CLAUDE.md (constitution + conductor workflow)
3. Human gate verdicts (`/gate` responses)
4. Status contract and reporting rules (EC-1)
5. Escalation rules (EC-2: 3-strike, BLOCKED protocol)
6. Rules in `.claude/rules/`
7. Task-specific dispatch instructions
8. Style preferences

Two conflicting rules at the same level: the narrower-scoped rule wins. Still tied → stop and ask the user.

### EC-5 — Context Economy

Paths in, paths out: dispatches and replies carry paths, never content (see `context-management.md`). A plan is sized to ONE implementer dispatch — 2–5 tasks the dispatched agent can finish with comfortable context headroom; when in doubt, split into the next plan file. Replies stay within their EC-1 cap unless a dispatch raises it explicitly.

## Violation Determination

- A reply omits the STATUS line, exceeds its cap plus status, or reports `DONE` with no cited evidence → Violation (EC-1).
- A sonnet task is retried with the same approach, or a fourth attempt runs on one problem without escalation → Violation (EC-2).
- `/gate cloud` is invoked without an explicit human `/gate` response → Violation (EC-2).
- A standard/large handoff rests on a model-judged verdict with no external oracle, or a producer accepts its own work → Violation (EC-3).
- A conflict is resolved by judgment instead of citing the EC-4 order → Violation (EC-4).
- A plan is emitted that cannot complete in one implementer dispatch → Violation (EC-5).

## Exceptions

- Quick-lane tasks (main session, hooks as gate) skip the EC-3 second-reviewer step: the hooks are the external oracle. Every other lane keeps the reviewer plus at least one oracle.

Tradeoff: EC-3 forbids self-shipping, so every standard+ change costs one reviewer pass and the ship gate; this buys detection of false "done" claims before they reach the living specs, which historically costs more to unwind than the review pass.
