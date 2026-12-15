---
name: forge-write-spec
description: Author lean 1-file briefs (standard) or delta specs + design (high-risk) with testable main-flow & high-risk scenarios.
---
# Spec authoring

## Standard tier — concise 1-file `brief.md`
Path: `.forge/changes/{change}/brief.md`
```markdown
# Brief: {change-name}
- **Projection**: standard — {one-line reason}
- **Outcome**: {what changes for the user/system}
- **In scope / Out of scope**: {explicit boundaries}
- **Must-not-change**: {regression guards}
- **Main flows & failure paths**:
  - Happy path: {Given/When/Then or concrete expected behavior}
  - Primary failure path(s): {concrete error/boundary behavior}
- **Verification**: {exact commands or observable checks}
```

## High-risk tier — `spec-delta.md` + `design.md` + optional `uat.md`
- **`spec-delta.md`**: `ADDED` / `MODIFIED` (old → new) / `REMOVED` requirements with
  testable scenarios focused on core behavior and high-risk boundaries (auth, data
  integrity, security/PII, compatibility). Read `.forge/specs/` first if living specs exist.
- **`design.md`**: chosen approach, rejected alternatives (1 line each), affected
  components, high-risk failure modes & mitigations.
- **`uat.md`** (optional): concise checklist of high-risk observable checks (<2 min each,
  riskiest first), delivered in the post-run report (never a blocking gate).

## Amendments & archive
- Mid-build changes append `## AMENDED {date}` + affected tasks; never rewrite prior history.
- At ship, if a `high-risk` change wrote `spec-delta.md`, merge deltas into
  `.forge/specs/{capability}/spec.md` and archive to `.forge/archive/{yyyymm}-{change}/`.
