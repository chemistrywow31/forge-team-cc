---
name: forge-git
description: Git discipline — atomic Conventional Commits, spike worktrees, revert-first rollback, human-only git push.
---
# Git discipline

## Commits
- One task = one atomic commit (tests included). Never mix unrelated tasks.
- Format: Conventional Commits `{type}({scope}): {imperative summary}` with optional
  `({task-id})` on planned tasks (e.g. `feat(auth): add token check (T1)` or
  `fix(ui): align submit button` in `fast` mode).
  Types: `feat`, `fix`, `test`, `refactor`, `chore`, `docs`, `infra`.
- Commit only after `<verify>` passes in this session (or explicitly note `NOT_RUN` when
  a check cannot run).
- Never commit: secrets, `.env*`, `*.pem`, generated dirs (see `CODEBASE.md` danger zones),
  `node_modules`, or model binaries.

## Branches & worktrees
- Standard/high-risk changes run on branch `forge/{change-name}`.
- Spikes run in a separate worktree: `git worktree add ../spike-{name} -b spike/{name}` —
  spike code NEVER merges; learnings feed the brief/spec, then a clean branch reimplements.

## Rollback & safety
- Bad commit → `git revert {hash}` (preserve history; avoid rebase/amend on shared branches).
- **NEVER**: `git push` (always human-only), force flags, `git reset --hard`, or `git rebase`
  on shared branches.

## Git as ground truth
`git log --oneline -10` is ground truth for completed work; `HANDOFF.json` is a pointer.
On conflict, trust git and update `HANDOFF.json`.
