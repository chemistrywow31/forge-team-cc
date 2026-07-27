---
name: forge-discover
description: Requirements interview protocol — batched questions, scale classification, proposal capture. Use when starting any change or when requirements are fuzzy.
---
# Discovery interview

## Cadence rules
- Batch by default: ONE message covering all topic areas below, grouped
  by topic, ordered by decision-impact (what changes the design most,
  first). ≤2 rounds typical; round 2 covers only what round 1 left open.
- Split into single-focus exchanges only when the user asks for it or
  when answers conflict and need untangling.
- Never re-ask: before every question, check proposal.md for an answer.
- User's idea unsound? Say it directly + give an alternative in the same
  reply. No "interesting approach", no "depends on your needs".

## Topic areas (adapt, don't recite)
1 Outcome: what becomes possible/stops hurting when this ships? Who uses it?
2 Scope edges: what is explicitly OUT? (capture as OUT-OF-SCOPE list)
3 Existing behavior: what must NOT change? (regression guard list)
4 Constraints: deadline-of-scope, perf/security/compliance, stack locks.
5 Verification: how will the user check it works? (seeds uat.md)

## Scale classification (announce + justify in one line)
quick ≤1h & ≤5 files & zero unknowns | standard 1h-2 days |
large >2 days (propose milestone split) | spike (modifier): unknowns
dominate the estimate — recommend a timeboxed worktree spike, say what
it must answer, then classify.
When between two lanes, pick the heavier and say why.

## proposal.md template
# Proposal: {change-name}
## Outcome  ## In scope  ## Out of scope  ## Must-not-change
## Constraints  ## Verification sketch  ## Scale: {lane} — {reason}
## Open questions
Write incrementally DURING the interview, not after.
