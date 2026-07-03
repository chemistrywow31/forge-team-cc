---
name: forge-write-spec
description: Author delta specs (ADDED/MODIFIED/REMOVED) with RFC 2119 + Given/When/Then, design.md, and ADR-lite entries. Use in the specify phase and for /amend.
---
# Delta spec authoring

## spec-delta.md template
# Spec Delta: {change-name}
## ADDED
### R1 (MUST) {requirement title}
{One-sentence requirement with RFC 2119 keyword.}
- Scenario: Given {precondition} When {action} Then {observable outcome}
## MODIFIED
### R{n} (was: {old id/title}) ...  (state old -> new explicitly)
## REMOVED
### {old id} — reason
## AMENDED {date}   (append-only during build; never rewrite history)

## Rules
- Every MUST/SHOULD has ≥1 testable scenario. No scenario = demote to MAY
  or write the scenario.
- Requirement = observable behavior. Implementation nouns (table names,
  function names) belong in design.md, not requirements.
- READ .forge/specs/ living specs before writing: MODIFIED/REMOVED must
  reference real current requirements; ADDED must not duplicate them.

## design.md template
# Design: {change-name}
## Approach (chosen)  ## Alternatives rejected (1 line + why, each)
## Affected components (from codebase-map)  ## Risks & mitigations
## ADR-lite  (also append to .forge/knowledge/decisions.md)
- [D-{yyyymmdd}-{n}] {decision} | {why} | {rejected alternatives}

## Three-dimension self-check (state each result; model-judged, advisory)
completeness: every proposal item covered by a requirement?
correctness: every scenario mechanically testable?
consistency: no contradiction with living specs (name the files you checked)?

## Archive (at ship)
Merge deltas into .forge/specs/{capability}/spec.md; move change folder to
.forge/archive/{yyyymm}-{change}/. Living specs stay the single truth.
