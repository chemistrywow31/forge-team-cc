# Forge Team — Claude Code Control Layer

@AGENTS.md

This file adds Claude Code–specific orchestration, Task dispatch, hooks, and slash commands
on top of the shared `AGENTS.md` SSOT. Skills in `.claude/skills/` carry procedures; agents
in `.claude/agents/` carry charters.

## Claude Code Orchestration Contract

- **Conductor & specialists**: the main session is the conductor; specialists in
  `.claude/agents/` are dispatched by name via the `Task` tool.
- **Subagent status contract**: subagent replies end with
  `STATUS: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`. Keep replies ≤500 chars +
  status (`code-reviewer`: ≤1500); put detail in files. `DONE` requires cited evidence
  (file paths or command output).
- **Paths over pasted walls**: pass file paths for large artifacts; brief inline context is
  fine when smaller than creating a file.
- **Interactive push boundary**: `.claude/settings.json` hard-denies `git push` by default
  (human-only in interactive Claude Code). Unattended feature-branch push + PR applies only
  under an external Bot Worker harness whose declarative policy permits it (see `AGENTS.md`).

## One Human Gate & Pipeline (`C1`/`C2` `standard` · `C3` `high-risk`)

The only routine human stop is **requirement confirmation** (for `C0`/`fast`, the user's
request is confirmation). Mid-run stops happen only for exact-operation safety (prod/cluster
mutation, cloud escalation, destructive commands, interactive `git push`), `/amend`, or
`BLOCKED` (`hooks/notify.sh` pings).

1. **Confirm**: intake → `C1`/`C2` (`standard`): 1-file `.forge/changes/{change}/brief.md`
   (conductor or optional `spec-analyst`); `C3` (`high-risk`): `spec-analyst` writes
   `spec-delta.md` + `design.md` + optional `uat.md`.
2. **Map (on-demand)**: dispatch `codebase-mapper` only when unfamiliar with touched modules
   or `.forge/knowledge/CODEBASE.md` is missing/stale.
3. **Plan**: concise `.forge/changes/{change}/plan.md` (2–5 tasks, exact file paths,
   runnable `<verify>` per task) + 3-point sanity check.
4. **Build**: dispatch `implementer` (disjoint modules may parallelize when safe). Per task:
   implement + focused tests → run `<verify>` → atomic commit → update
   `.forge/state/HANDOFF.json` (and hand off at ~40% context). 3rd strike → fresh respawn
   with `forge-debug`.
5. **Review**: per `AGENTS.md` C0–C3 table (`C0`: none; `C1`: lightweight `code-reviewer`;
   `C2`: standard `code-reviewer`; `C3`: `code-reviewer` + Architect final gate).
6. **Ship**: deliver one-message post-run report (commits + one-liners · oracle tails or
   explicit `NOT_RUN` + reason · review verdict if run · risk-ordered verification
   checklist). If `C3` wrote `spec-delta.md`, merge into `.forge/specs/` and archive to
   `.forge/archive/`.

## Dispatch & Roster

Dispatches specify: `agent`, `scope` (one sentence), `inputs` (file paths + required
`SKILL.md` paths), `outputs`, and `constraints` (C0–C3 tier/projection, triggers fired).
Start a fresh agent per dispatch; continue an agent only to repair its just-returned output.

| Agent | Charter | Always-loaded skills | On-dispatch skills |
|---|---|---|---|
| `spec-analyst` | discovery, brief/spec/design, lean plans, amendments | `forge-discover`, `forge-write-spec` | `forge-plan-tasks`, `stack-*` |
| `implementer` | executes plan tasks, focused tests, atomic commits, recovery | `forge-tdd`, `forge-git`, `forge-handoff` | `forge-debug`, `stack-*` |
| `code-reviewer` | C1–C3 diff-vs-spec review (`HIGH`-only blocking) | `forge-review` | `stack-*` |
| `codebase-mapper` | on-demand lean `CODEBASE.md` (+ optional `ARCHITECTURE.md`) | `forge-map-codebase` | — |
| `ops-engineer` | K8s/OpenShift/CI, offline oracles; prod always human-gated | `forge-git`, `stack-k8s-openshift` | — |

Agents inherit the active session model (no hardcoded `model:` pins). Max 2 `stack-*` skills
per dispatch. `Load forge-x` means `Read .claude/skills/forge-x/SKILL.md`.

## Hooks, Permissions & Commands

- **Safety layer**: `.claude/settings.json` enforces native `permissions.deny`/`ask` plus
  three fail-safe hooks — `hooks/block-danger.sh` (destructive shell / `git push` / `.env`),
  `hooks/commit-msg.sh` (Conventional Commits), and `hooks/notify.sh` (Notification ping).
  Read-only isolation (`code-reviewer`) is enforced by agent `tools:` frontmatter. When a
  hook blocks: fix and retry, never bypass (3rd identical block → `BLOCKED`); never move
  permissions to environment variables.
- **Commands**: `/forge <task> [--fast|--standard|--high-risk] [--spike]` (empty resumes
  `HANDOFF.json`) · `/status` · `/gate <approve|revise|reject|abort|hold>` · `/amend <what>`
  · `/pause` · `/resume`.

## Communication & Output Style

User-facing output defaults to `.claude/output-styles/i-have-adhd.md` (`outputStyle` in
`.claude/settings.json`) and communicates in the user's language (`zh-TW` expected; technical
terms may stay English). Both are user-configurable — see `README.md`.
