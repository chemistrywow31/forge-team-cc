---
name: forge-map-codebase
description: Produce or refresh knowledge/codebase-map.md — the ≤300-line repo map every agent reads first. Use before specify/plan on a stale map.
---
# Codebase mapping

## Map template (sections mandatory, ≤300 lines total)
# Codebase Map — {repo} @ {HEAD-hash} ({date})
## Layout        — dir tree, top 2 levels + notable dirs, one-line purposes
## Stack & build — languages, frameworks, build/test/lint commands (exact)
## Entry points  — mains, route registries, cron/jobs, manifests dir
## Conventions   — per language: naming, error style, test layout; ONE
                   exemplar file each ("imitate src/api/users.go")
## Dependencies  — top external deps + role; internal module boundaries
## Danger zones  — generated dirs, migrations, >1000-line files, untested
                   areas, legacy quarantine
## Freshness     — HEAD hash + `git diff --stat {hash}..HEAD | tail -1`

## Rules
- Compression over inventory: map, don't mirror. Evict detail that no
  agent decision needs.
- Every convention claim cites an exemplar file you actually read.
- Refresh mode: diff since map's hash; touch only changed sections.
- Drift trigger for conductor: >20 files changed since map hash.
