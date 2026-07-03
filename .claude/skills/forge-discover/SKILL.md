---
name: forge-discover
description: Requirements interview protocol — one focus at a time, scale classification, proposal capture. Use when starting any change or when requirements are fuzzy.
---
# Discovery interview

## Cadence rules
- ONE focus per exchange; ≤3 questions per reply; questions ordered by
  decision-impact (what changes the design most, first).
- Never re-ask: before every question, check proposal.md for an answer.
- Every 3-4 exchanges: interim summary (Confirmed / Open / Next topic),
  then continue only after user confirms.
- User's idea unsound? Say it directly + give an alternative in the same
  reply. No "interesting approach", no "depends on your needs".

## Question sequence (adapt, don't recite)
1 Outcome: what becomes possible/stops hurting when this ships? Who uses it?
2 Scope edges: what is explicitly OUT? (capture as OUT-OF-SCOPE list)
3 Existing behavior: what must NOT change? (regression guard list)
4 Constraints: deadline-of-scope, perf/security/compliance, stack locks.
5 Verification: how will the user check it works? (seeds uat.md)

## Scale classification (announce + justify in one line)
micro <30min & ≤2 files & zero unknowns | small 30min-2h | medium 2-8h |
large >1d (propose milestone split) | exploratory: unknowns dominate the
estimate — recommend spike-then-spec and say what the spike must answer.
When between two lanes, pick the heavier and say why.

## proposal.md template
# Proposal: {change-name}
## Outcome  ## In scope  ## Out of scope  ## Must-not-change
## Constraints  ## Verification sketch  ## Scale: {lane} — {reason}
## Open questions
Write incrementally DURING the interview, not after.
