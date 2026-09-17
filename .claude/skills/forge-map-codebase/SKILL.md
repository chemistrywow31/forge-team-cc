---
name: forge-map-codebase
description: Produce or refresh the knowledge doc set — full project knowledge (architecture, stack, deployment, integrations, conventions, testing, concerns) plus module maps, freshness-tracked. Use for brownfield onboarding and whenever docs go stale.
---
# Codebase mapping — the knowledge doc set

Output root: `.forge/knowledge/codebase/`. Every doc header:
`{doc} — {repo} @ {HEAD-hash} ({date})`. Budgets are hard; evict the least
load-bearing detail, never the freshness header.

## The doc set

- **INDEX.md** (≤120 lines) — entry point every agent reads first: 2-level dir tree
  with one-line purposes; table of all docs w/ their HEAD hashes; module list.
- **ARCHITECTURE.md** (≤250) — components and boundaries, data flow (request → response,
  jobs, events), state ownership, key design decisions with WHY, diagrams as ASCII/
  mermaid where they pay.
- **STACK.md** (≤120) — languages + versions, frameworks, package managers; EXACT
  build/test/lint/typecheck/run commands (run them to confirm; paste working forms).
- **CONVENTIONS.md** (≤150) — per language: naming, error handling, import style,
  logging; ONE exemplar file per convention ("imitate src/api/users.go").
- **TESTING.md** (≤120) — frameworks/runners, test layout, how to run one test / one
  file / all, fixture patterns, coverage state + known gaps.
- **INTEGRATIONS.md** (≤150) — every external touchpoint: services/APIs (with client
  location), databases + schema/migration home, queues/events, auth providers,
  config + secrets SOURCES (never values), webhooks in/out.
- **DEPLOYMENT.md** (≤150) — CI/CD pipelines (files, stages), environments, manifest/
  infra locations, release process, rollback process, observability entry points.
- **CONCERNS.md** (≤150) — danger zones: generated dirs (never edit), migration dirs,
  files >1000 lines, untested areas, known debt, legacy quarantine, footguns.
- **modules/{name}.md** (≤150 each; at scale) — per bounded module: purpose, public
  interface, internal layout, direct deps, tests home, module-specific conventions.

Small repo (roughly <300 files, one module)? INDEX + ARCHITECTURE + STACK +
CONVENTIONS + CONCERNS may suffice — say which docs you skipped and why.

## Method

1. **Oracle-derived sections first** — run commands, paste digests: `git ls-files`
   tree · dependency lists (`go list -m all` / package.json / pyproject / go.mod) ·
   route/handler tables (grep registrations) · CI files · manifest dirs · LOC and
   test-file counts per dir. Model judgment covers only: conventions, architecture
   narrative, danger calls.
2. **Evidence rule** — every judgment claim cites ≥1 exemplar file actually read
   (≥2 representative files per language for conventions).
3. **Compression over inventory** — map, don't mirror; no exhaustive file lists.

## Fan-out protocol (large repos)

The conductor may dispatch several mappers in parallel (read-only ⇒ safe):
one per dimension (architecture / integrations+deployment / conventions+testing /
concerns) or one per module. Each writes ONLY its assigned doc(s). A final pass
(conductor or one mapper) assembles INDEX.md and cross-checks contradictions.

## Refresh mode

Dispatched with existing docs: `git diff --stat {doc-hash}..HEAD` per doc; update only
docs whose covered paths changed; bump that doc's hash; keep budgets. INDEX.md hash
table is updated last. Conductor's staleness trigger: >20 files changed since a doc's
hash.

## Human architecture doc (on request)

When the dispatch asks for a human-facing ARCHITECTURE overview (onboarding,
stakeholders), write it as a SEPARATE deliverable in the change folder — narrative +
diagrams, no budgets — sourced from the doc set, never replacing it.
