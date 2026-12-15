---
name: forge-discover
description: Requirements interview — batched questions, risk-projection call, concise brief capture. Use when requirements are open or fuzzy.
---
# Discovery interview

## Cadence
- Batch by default: ONE message covering all open topics, grouped and ordered by decision
  impact (≤2 rounds typical; round 2 covers only what round 1 left open).
- Never re-ask anything already answered in conversation or `brief.md`.
- Unsound idea? State why directly and propose a better alternative in the same reply.
- This conversation IS the human gate: once confirmed, the run proceeds unattended —
  surface material ambiguities now.

## Topic areas (adapt, don't recite)
1. **Outcome**: what becomes possible or stops hurting?
2. **Scope edges**: what is explicitly OUT?
3. **Must-not-change**: regression guard list.
4. **Constraints**: perf, security/PII, compatibility, stack locks.
5. **Verification**: how main flows and high-risk boundaries will be verified.

## Complexity tier & risk projection
Classify honestly into `C0`–`C3` (mapped to `fast`, `standard`, or `high-risk`, plus
`spike` if unknowns dominate) using the table in `AGENTS.md`. Announce tier + one-line
reason; between two tiers, pick the higher.
