---
name: forge-git
description: Git discipline — atomic commits, conventional messages, worktrees for spikes, revert-first rollback. Use in every session that commits.
---
# Git discipline

## Commits
- One task = one commit (REFACTOR may add one more). Never mix tasks.
- Format: `{type}({scope}): {imperative summary} ({task-id})`
  types: feat fix test refactor chore docs infra
- Commit only when the task's <verify> passed THIS session. The suite is
  the gate, not your confidence.
- Never commit: secrets, .env, generated dirs (see codebase-map Danger
  zones), node_modules, model files.

## Branches & worktrees
- Changes run on branch `forge/{change-name}`.
- exploratory lane: separate worktree `git worktree add
  ../spike-{name} -b spike/{name}` — spike code NEVER merges; learnings
  become spec-delta, then a clean lane reimplements.

## Rollback
- Bad task -> `git revert {hash}` (history is audit trail; no rebase/
  amend on forge branches). HANDOFF.json completed[] entry gets
  `"reverted": true`.
- NEVER: push --force, reset --hard on shared branches, rebase published
  history, `git push` at all unless the dispatch explicitly grants it.

## As state (continuation trust rule)
`git log --oneline -10` is ground truth for what happened; HANDOFF.json
is the pointer. Conflict -> trust git, fix the file.
