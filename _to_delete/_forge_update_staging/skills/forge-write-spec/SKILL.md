---
name: forge-write-spec
description: Author delta specs (ADDED/MODIFIED/REMOVED) with RFC 2119 + Given/When/Then, design.md, ADR-lite, and the UAT checklist for the post-run report.
---
# Delta spec authoring

## spec-delta.md template
# Spec Delta: {change-name}
## ADDED
### R1 (MUST) {title}
{One sentence with RFC 2119 keyword.}
- Scenario: Given {precondition} When {action} Then {observable outcome}
## MODIFIED   (state old → new explicitly)
## REMOVED    ({old id} — reason)
## AMENDED {date}   (append-only during build; never rewrite history)

## Rules
- Every MUST/SHOULD has ≥1 testable scenario; no scenario → demote to MAY or write one.
- Requirements = observable behavior; implementation nouns go to design.md.
- READ .forge/specs/ living specs first: MODIFIED/REMOVED must reference real current
  requirements; ADDED must not duplicate them.

## design.md template
# Design: {change-name}
## Approach (chosen)  ## Alternatives rejected (1 line why, each)
## Affected components (from the knowledge docs)  ## Risks & mitigations
## ADR-lite  (append to .forge/knowledge/decisions.md)
- [D-{yyyymmdd}-{n}] {decision} | {why} | {rejected}

## uat.md
One yes/no question per R-id, answerable in <2 minutes, riskiest first.
Delivered inside the POST-RUN REPORT for async human verification — it is not a
blocking gate. Keep questions concrete ("call X, expect 429 with Retry-After").

## Self-check (state each result in one line; advisory)
completeness: every proposal item covered? · correctness: every scenario mechanically
testable? · consistency: no contradiction with living specs (name the files checked)?

## Archive (automatic at ship)
Merge deltas into .forge/specs/{capability}/spec.md; move the change folder to
.forge/archive/{yyyymm}-{change}/. Living specs stay the single truth.
