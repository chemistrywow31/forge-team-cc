---
name: forge-map-codebase
description: On-demand lean codebase map — produces or refreshes CODEBASE.md (layout, verified commands, conventions, danger zones) plus optional ARCHITECTURE.md on large repos.
---
# Codebase mapping (on-demand)

Output root: `.forge/knowledge/`. Every doc header:
`# {Doc} — {repo} @ {HEAD-hash} ({date})`. Respect line budgets; compress, don't mirror.

## Primary deliverable: `.forge/knowledge/CODEBASE.md` (≤150 lines)
1. **Layout**: 2-level directory tree with one-line purpose per key directory.
2. **Stack & Verified Commands**: languages/frameworks + EXACT working commands for build,
   targeted test (one file/test), lint, and typecheck (run them to confirm; never guess).
3. **Conventions**: naming, error handling, and test style — cite ≥1 exemplar file you
   actually read per primary language (e.g. "imitate `src/api/users.go`").
4. **Danger Zones**: generated dirs (never edit), migrations, auth/security boundaries,
   config/secret sources (never values), and known footguns.

## Optional deep-dives (large repos or on explicit request only)
- `.forge/knowledge/ARCHITECTURE.md` (≤150 lines): component boundaries, data flow,
  external integrations, CI/deployment entry points.
- `.forge/knowledge/modules/{name}.md` (≤120 lines): bounded-module interface & tests home.

## Method & refresh
- Run commands first (`git ls-files`, manifests, CI files) to derive facts; reserve model
  judgment for conventions and danger zones.
- Dispatch on demand only (brownfield onboarding or when touched modules drifted from
  `CODEBASE.md`). On refresh, inspect `git diff --stat {doc-hash}..HEAD`, update only
  affected sections, and bump the `HEAD` hash.
