---
name: forge-git
description: Git discipline — atomic Conventional Commits, isolated spike worktrees, parallel worktree safety, and push/rollback boundaries.
---
# Git discipline

## Commits
- One task = one atomic commit (tests included). Never mix unrelated tasks.
- Format: Conventional Commits `{type}({scope}): {imperative summary}` with optional
  `({task-id})` on planned tasks (e.g. `feat(auth): add token check (T1)` or
  `fix(ui): align submit button` in `C0`/`fast` mode).
  Types: `feat`, `fix`, `test`, `refactor`, `chore`, `docs`, `infra`.
- Commit only after `<verify>` passes in this session (or explicitly note `NOT_RUN` when
  a check cannot run).
- Never commit: secrets, `.env*`, `*.pem`, generated dirs (see `CODEBASE.md` danger zones),
  `node_modules`, or model binaries.

## Branches & isolated worktrees (Pattern B)
- Standard/high-risk changes run on an isolated feature branch (e.g. `forge/{change-name}`).
- Spikes run in an isolated worktree outside the parent workspace root:
  `git worktree add "${WORKTREE_ROOT:-/tmp/worktrees}/spike-{name}" -b spike/{name}`
  — **NEVER** create worktrees, clones, or scratch files directly under `../` (the parent
  project root). Spike code NEVER merges; learnings feed the brief/spec, then a clean
  branch reimplements.
- **Parallel worktree safety**: **NEVER** run `git worktree prune` or `git gc --prune`
  (can corrupt active sibling worktrees sharing repo storage). Clean up only your own
  finished spike via `git worktree remove <path>`.

## Push, rollback & safety
- **Interactive Claude Code default**: `git push` is human-only (hard-denied in
  `.claude/settings.json` + `hooks/block-danger.sh`).
- **Unattended Bot Worker contract** (only when dispatched in an isolated worktree by a
  harness whose declarative policy permits branch push): allowed to commit on the assigned
  feature branch, push that feature branch to `origin`, and open a non-draft PR.
- Bad commit → `git revert {hash}` (preserve history; avoid rebase/amend on shared branches).
- **HARD-BLOCKED (all runners)**: direct push to `main`/`master`, force-push (`-f` /
  `--force` / `--force-with-lease`), unauthorized merge/deploy, `git reset --hard`, or
  `git rebase` on shared branches. Never bypass permissions via environment variables.

## Git as ground truth
`git log --oneline -10` is ground truth for completed work; `HANDOFF.json` is a pointer.
On conflict, trust git and update `HANDOFF.json`.
