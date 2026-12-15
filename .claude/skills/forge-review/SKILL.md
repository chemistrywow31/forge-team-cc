---
name: forge-review
description: C1–C3 diff-vs-spec review — blocks ONLY on HIGH/severe findings; MED/LOW reported as non-blocking ADVISORY.
---
# Review protocol

## When review runs
Governed by the C0–C3 table in `AGENTS.md`: `C0` skips independent review (CI green →
merge); `C1` gets 1 lightweight review (`HIGH`-only); `C2` gets standard review
(`HIGH`-only); `C3` (`high-risk`) always runs independent review + Architect final gate.

## Scope
Review `git diff {base}..HEAD` against the confirmed brief/spec and plan. Read unchanged
code only for context — never re-litigate pre-existing code.

## Review lenses
- **A. Core compliance & scope**: verify main flows and core requirements are satisfied
  with `file:line` proof; flag unexplained hunks outside task scope.
- **B. Severe quality & test honesty**: check for high-risk severe defects (main flow
  broken, data corruption/loss, security/auth/PII/path-safety leak, breaks `main`,
  unhandled primary failure paths) and test honesty (no weakened assertions, skips,
  hardcoded fixtures, or pure implementation-mock tests).

## Severity & blocking bar
- **`high` (BLOCKING — triggers `NEEDS_WORK` or `BLOCKED`)**: main flow broken · data
  corruption/loss · security/auth/PII/path-safety leak · breaks `main` · unmet core
  requirement · test dishonesty.
- **`med` (NON-BLOCKING → `ADVISORY`)**: works today; speculative load, edge-case, or
  future-change hardening.
- **`low` (NON-BLOCKING → `ADVISORY`)**: style, naming, minor cleanup, dead import.

## Verdict rules
- `SHIP`: zero `high` findings (even if `ADVISORY` items exist).
- `NEEDS_WORK`: ≥1 fixable `high` finding with `file:line` evidence + fix direction.
- `BLOCKED`: spec conflict or unreviewable diff.
Mark uncertain findings `(uncertain)` — never suppress, never inflate to `high`.
