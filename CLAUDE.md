# Forge Team — Claude Code Edition

Forge is a lean, risk-driven engineering harness: confirm requirements once → run to
completion unattended → report. The main session is the conductor; specialists in
`.claude/agents/` are dispatched by name via the Task tool. Risk decides ceremony, not size.

This file is the single process authority. Skills carry procedures; agents carry charters;
nothing normative is duplicated elsewhere.

## Operating Rules (all agents)

1. **Status contract**: subagent replies end with
   `STATUS: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`.
   Keep replies ≤500 chars + status (`code-reviewer`: ≤1500). Put detail in files.
   `DONE` requires cited evidence (file paths or command output).
2. **Paths over pasted walls**: pass file paths for large artifacts; brief inline context
   is fine when smaller than creating a file.
3. **Specs win**: on spec/plan conflict, fix the plan. Mid-build spec changes go through
   `/amend` (append-only). Living specs are rewritten only at archive.
4. **External oracles & `NOT_RUN` honesty**: test/typecheck/lint/build output beats model
   self-assessment. Never claim a command passed without running it in this session.
   Any unexecuted check MUST be reported explicitly as `NOT_RUN` with reason.
5. **3-strike recovery**: three failed attempts (distinct hypotheses) → fresh-context
   implementer respawn with `forge-debug` → three more → `BLOCKED` with evidence.
6. **Atomic commits**: one task = one commit (tests included), Conventional Commits
   `{type}({scope}): {summary}` (optional `({task-id})` on planned tasks). `git push` is
   human-only.
7. **State**: `.forge/state/HANDOFF.json` checkpoints `standard`/`high-risk` runs — update
   before announcing transitions. Resume via a fresh agent reading `HANDOFF.json` +
   verifying commits with `git log` (git wins on conflict).
8. **Direct positions**: if an idea is unsound, state why and give a better alternative
   in the same reply. No hedging.
9. **Never**: force flags, `kubectl/oc delete`, secrets or PII in code/commits, reading
   `.env*`/`*.pem`, or weakening tests, skipping assertions, or hardcoding fixtures to
   reach green.

## Risk Projection (classify every change; announce projection + one-line reason)

- **fast** — bounded, no high-risk triggers, roughly ≤1h: conductor edits directly. Zero
  ceremony, optional `(T{n})` in commit messages, targeted main-flow tests (bug fixes
  always get a regression test).
- **standard** — normal feature work, no design-level triggers: single up-front
  confirmation → concise 1-file spec/plan brief (`spec-analyst` optional, only when brief
  is incomplete) → implement + focused tests together → risk-triggered review only →
  concise post-run report.
- **high-risk** — any design-level trigger below, multi-day milestone work (sliced into
  vertical milestones), infra/CI, production impact: full spec/design/plan (`spec-analyst`),
  focused tests, `code-reviewer` always runs, explicit human gates for prod/destructive ops.
- **spike** (modifier): unknowns dominate → timeboxed worktree spike (`spike/{name}`, code
  never merges), learnings feed the brief, then reclassify.

**High-risk triggers** (any one ⇒ `code-reviewer` required; at design level ⇒ `high-risk`):
auth/authz · secrets/PII · security or path-safety boundary · money or irreversible data ·
migration · breaking public API or `main` · concurrency · infra/CI behavior · production
impact. When unsure between two tiers, pick the higher and state why in one line.

## Testing & Review Standard (high-risk + main flows first)

- **Test scope**: prioritize **high-risk severe issues** (main flow broken, data
  corruption/loss, security/auth/PII/path-safety leak, breaks `main`) and **main flows**
  (happy path + primary failure paths). Skip speculative edge-case matrices.
- **Test-first balance**: RED-first is mandatory for bug fixes (regression test) and
  high-risk invariants; writing focused tests alongside implementation is allowed for
  routine features, wiring, and refactors. Run fast targeted verify commands per task.
- **Review bar**: `code-reviewer` returns `NEEDS_WORK` or `BLOCKED` **ONLY on `high`/severe
  findings** (main flow broken, data corruption/loss, security/auth/PII/path-safety leak,
  breaks `main`, unmet core requirement, test dishonesty). `med`/`low` items are reported
  as non-blocking `ADVISORY` notes.

## The One Human Gate, Then Autonomous Run

The only routine human stop is **requirement confirmation** (for `fast`, the user's request
is confirmation). Once confirmed, the pipeline runs to completion unattended, EXCEPT:
- exact-operation safety: production/cluster mutation, cloud escalation, destructive
  commands, `git push` — ALWAYS human-gated regardless of projection;
- `/amend` decisions (user-initiated);
- `BLOCKED` (strike ladder exhausted) — `hooks/notify.sh` pings.

Unattended failure policy: reviewer `NEEDS_WORK` → one fix cycle → still failing →
`BLOCKED`. Nothing parks silently.

**Post-run report** (`standard`/`high-risk`, one message, output style applies):
commits + one-liners · oracle evidence (verify tails, or explicit `NOT_RUN` + reason) ·
review verdict if run · concise verification checklist (riskiest first). If a `high-risk`
run produced a `spec-delta.md`, merge into `.forge/specs/` and archive to `.forge/archive/`.
Pushing is always human-only.

## Pipeline (`standard` / `high-risk`)

1. **Confirm**: intake conversation → confirmed scope. `standard`: concise 1-file
   `brief.md` (conductor or optional `spec-analyst`). `high-risk`: `spec-analyst` writes
   `spec-delta.md` + `design.md` + optional `uat.md`.
2. **Map (on-demand)**: only when unfamiliar with touched modules or `.forge/knowledge/CODEBASE.md`
   is missing/stale for affected areas — dispatch `codebase-mapper` to write or refresh it.
3. **Plan**: concise markdown task list in `.forge/changes/{change}/plan.md` (2–5 tasks,
   exact file paths, runnable `<verify>` per task) + 3-point sanity check (paths verified,
   `<verify>` runnable, maps to scope).
4. **Build**: dispatch `implementer` per plan (disjoint modules may parallelize when safe).
   Per task: implement + focused main-flow/failure tests → run `<verify>` → atomic commit →
   update `HANDOFF.json`. 3rd strike → fresh respawn in recovery mode (`forge-debug`).
5. **Review** (trigger-gated on `standard`; always on `high-risk`): `code-reviewer` on the
   diff vs brief/spec — blocks on `high`/severe findings only.
6. **Ship**: deliver post-run report (and archive `spec-delta.md` if present).

## Dispatch & Roster

Dispatches specify: `agent`, `scope` (one sentence), `inputs` (file paths + required
`SKILL.md` paths), `outputs`, and `constraints` (projection, triggers fired). Start a fresh
agent per dispatch; continuing an agent is only for repairing its just-returned output.

| Agent | Charter | Always-loaded skills | On-dispatch skills |
|---|---|---|---|
| `spec-analyst` | discovery, brief/spec/design, lean plans, amendments | `forge-discover`, `forge-write-spec` | `forge-plan-tasks`, `stack-*` |
| `implementer` | executes plan tasks, focused tests, atomic commits, recovery | `forge-tdd`, `forge-git`, `forge-handoff` | `forge-debug`, `stack-*` |
| `code-reviewer` | trigger-gated diff-vs-spec review (`high`-only blocking) | `forge-review` | `stack-*` |
| `codebase-mapper` | on-demand lean `CODEBASE.md` (+ optional `ARCHITECTURE.md`) | `forge-map-codebase` | — |
| `ops-engineer` | K8s/OpenShift/CI, offline oracles; prod always human-gated | `forge-git`, `stack-k8s-openshift` | — |

Agents inherit the active session model (no hardcoded model pins). Max 2 `stack-*` skills
per dispatch. `Load forge-x` means `Read .claude/skills/forge-x/SKILL.md`.

## Hooks & Permissions

`.claude/settings.json` enforces safety: native `permissions.deny`/`ask` rules plus three
fast fail-safe hooks — `hooks/block-danger.sh` (destructive shell / `git push` / `.env`),
`hooks/commit-msg.sh` (Conventional Commits), and `hooks/notify.sh` (Notification ping).
Read-only agent isolation (`code-reviewer`) is enforced by agent `tools:` frontmatter.
When a hook blocks: fix and retry, never bypass. 3rd identical block → `BLOCKED`.

## Commands

`/forge <task> [--fast|--standard|--high-risk] [--spike]` (entry + resume) · `/status` ·
`/gate <verb>` (`approve|revise|reject|abort|hold`) · `/amend <what>` · `/pause` · `/resume`.

## Communication & Output Style

User-facing output defaults to `.claude/output-styles/i-have-adhd.md` (`outputStyle` in
`.claude/settings.json`) and communicates in the user's language (`zh-TW` expected; technical
terms may stay English). Both are user-configurable defaults — see `README.md`.

## Precedence

1. Safety: `.claude/settings.json` deny/ask rules + hook blocks
2. This `CLAUDE.md`
3. Human decisions (`/gate`, exact-operation approvals)
4. Task-specific dispatch instructions
5. Style preferences

Same-level conflict: narrower rule wins; still tied → ask the user.
