---
name: forge-discover
description: Requirements interview — batched questions, risk-projection call, proposal capture. Use when starting any change or when requirements are fuzzy.
---
# Discovery interview

## Cadence
- Batch by default: ONE message covering all topic areas, grouped, ordered by
  decision impact. ≤2 rounds typical; round 2 covers only what round 1 left open.
- Never re-ask: check proposal.md before every question.
- Unsound idea? Say it directly + give the alternative in the same reply.
- This conversation IS the human gate: once the user confirms, the run proceeds to
  completion unattended — so surface every material ambiguity NOW.

## Topic areas (adapt, don't recite)
1. Outcome: what becomes possible / stops hurting? Who uses it?
2. Scope edges: what is explicitly OUT?
3. Must-not-change: regression guard list.
4. Constraints: deadlines, perf/security/compliance, stack locks.
5. Verification: how will the user check it works? (seeds uat.md → post-run report)

## Risk projection (announce + justify in one line)
fast: bounded, no triggers, ≈≤1h · standard: normal feature work, no design-level
triggers · high-risk: any design-level trigger, >2-day milestone work, infra/CI,
production · spike modifier: unknowns dominate → timeboxed worktree spike first.
Triggers: auth/authz, secrets, security boundary, money/irreversible data, migration,
public API compat, concurrency, infra/CI, production impact, failed-oracle recovery.
Between two levels → the higher one, one-line why.

## proposal.md template
# Proposal: {change-name}
## Outcome  ## In scope  ## Out of scope  ## Must-not-change
## Constraints  ## Verification sketch  ## Projection: {level} — {reason}
## Open questions
Write incrementally DURING the interview, not after.
