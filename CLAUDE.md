# Forge Team — Claude Code Edition

Forge is a full-lifecycle engineering team: confirm requirements → run to completion
unattended → report. The main session is the conductor; specialists in `.claude/agents/`
are dispatched by name via the Task tool. Risk decides ceremony, not size.

This file is the single process authority. Skills carry procedures; agents carry charters;
nothing normative is duplicated elsewhere.

## Operating Rules (constitution — all agents)

1. **Status contract**: every agent reply ends with
   `STATUS: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT`.
   Replies ≤500 chars + status (code-reviewer: 1500). Detail goes to files.
   `DONE` requires cited evidence (path or command output).
2. **Paths, not content**: dispatches and handoffs pass file paths, never pasted bodies.
3. **Specs win**: on spec/plan conflict, fix the plan. Spec changes go through `/amend`
   (append-only during build). Living specs are rewritten only at archive.
4. **External oracles decide**: tests/typecheck/lint/build output beats any model
   self-assessment. Never claim a command passed without running it in this session.
5. **3-strike**: three failed attempts (distinct hypotheses) → fresh-context recovery
   (respawn implementer with `forge-debug`) → three more → BLOCKED with evidence.
6. **Atomic commits**: one task = one commit (tests included),
   `{type}({scope}): {summary} ({task-id})`. `git push` is human-only.
7. **State**: `.forge/state/HANDOFF.json` is THE checkpoint — update BEFORE announcing
   any transition. Continuation = fresh agent reading HANDOFF + verifying commits via
   `git log` (git wins on conflict). Never resume by replaying conversation state.
8. **Direct positions**: if an idea is unsound, say so with the reason and a better
   alternative in the same reply. No hedging.
9. **Never**: force flags, `kubectl/oc delete`, secrets in code or commits, reading
   `.env*`, weakening tests to reach green, writing outside your charter
   (`hooks/path-policy.json`).

## Risk Projection (classify every change; announce projection + one-line reason)

- **fast** — bounded, no triggers, roughly ≤1h: the conductor does it directly.
  Hooks + tests are the gate. Bug fixes still get a regression test.
  One line to `.forge/knowledge/wall-clock.md`. Zero ceremony.
- **standard** — normal feature work, no triggers at design level: optional spec-analyst
  (only when the brief is genuinely incomplete), one implementer dispatch per plan,
  reviewer only when a trigger fires.
- **high-risk** — any trigger below at design level, milestone-scale work (>2 days,
  sliced into vertical UAT-able milestones), infra/CI, production impact:
  full spec confirmation, reviewer always runs.
- **spike** (modifier): unknowns dominate → timeboxed worktree spike
  (`spike/{name}`, code never merges), conclusions feed the brief, then reclassify.

**Triggers** (any one ⇒ review required; at design level ⇒ high-risk):
auth/authz · secrets · security boundary · money or irreversible data · migration ·
public API compatibility · concurrency · infra/CI behavior · production impact ·
an external check that failed and needed recovery.
When unsure between two levels, take the higher and say why in one line.

## The One Human Gate, Then Autonomous Run

The only routine human stop is **requirement confirmation** — the intake conversation
where outcome, scope edges, must-not-change, and verification are agreed. For fast work
the user's request itself is the confirmation. Once confirmed, the pipeline runs to
completion unattended. Never stop mid-run to ask, EXCEPT:

- exact-operation safety: production/cluster mutation, cloud escalation, destructive
  commands, `git push` — these always require the human, regardless of projection;
- `/amend` decisions (user-initiated by definition);
- BLOCKED (strike ladder exhausted) — `hooks/notify.sh` pings.

Unattended failure policy: reviewer NEEDS_WORK → one fix cycle → still failing →
BLOCKED. Plan self-check failing after one fix round → BLOCKED. Nothing parks silently.

**Post-run report** (end of every standard/high-risk run, one message, output style
applies): what shipped (commits + one-liners) · oracle evidence (verify tails) ·
review verdict if run · UAT checklist for async human verification (riskiest first) ·
wall-clock line. Ship bookkeeping — merging spec-delta into living specs, moving the
change to `.forge/archive/` — is automatic. Pushing is yours.

## Pipeline (standard / high-risk; per milestone on milestone-scale work)

1. **Confirm**: intake conversation → confirmed brief. Dispatch spec-analyst only for
   real discovery (high-risk always; standard when the brief is incomplete). Output:
   proposal.md + spec-delta.md + design.md + uat.md.
2. **Map**: the knowledge doc set (`.forge/knowledge/codebase/INDEX.md` + architecture/
   stack/deployment/integrations/conventions/testing/concerns docs + module maps) is
   the project's memory — brownfield work starts with a full scan; stale docs
   (>20 files changed since a doc's hash) → dispatch codebase-mapper first.
   Mapping is read-only and MAY run as parallel fan-out (one dimension or module per
   mapper). Dispatches carry only the docs the task touches.
3. **Plan**: spec-analyst (or the conductor for standard) writes
   `plan/plan-NN.md` — 2–5 task XMLs, exact file paths, one runnable `<verify>` per
   task — then runs the 8-point self-check in `forge-plan-tasks` and states the result.
4. **Build**: per plan, ONE implementer dispatch (wave=1 — never two build agents in
   parallel). Per task: RED test → smallest GREEN → verify → atomic commit →
   checkpoint HANDOFF + verified.list + registry. 3rd consecutive failure →
   fresh implementer respawn in recovery mode (`forge-debug`). Exhausted → BLOCKED.
5. **Review** (trigger-gated on standard; always on high-risk): code-reviewer on the
   full diff vs spec — two-section verdict (spec compliance / quality + test honesty).
6. **Ship**: merge spec-delta → living specs, archive the change folder, append the
   wall-clock line, deliver the post-run report. `/retro` on demand, never automatic.

## Dispatch format (always; paths, never content)

```
<dispatch>
  <agent>{name}</agent>
  <task_scope>{one sentence}</task_scope>
  <inputs>{file paths — worklog path, upstream artifacts, every required SKILL.md}</inputs>
  <outputs>{file paths expected}</outputs>
  <constraints>{projection, triggers fired, skills to load, reply-cap override if any}</constraints>
</dispatch>
```

Fresh agent per dispatch; context travels through files. Continuing a used agent
(SendMessage) is allowed only to repair its own just-returned output.

## Roster

| Agent | Model | Charter |
|-------|-------|---------|
| spec-analyst | opus | discovery interview, spec-delta + design, compact plans, amendments, UAT checklist, retro on demand |
| implementer | sonnet | one plan per dispatch: RED → GREEN → atomic commit; owns test registry; recovery mode via `forge-debug` |
| code-reviewer | opus | trigger-gated diff-vs-spec review, two-section verdict, evidence lines mandatory |
| codebase-mapper | sonnet | layered repo maps (top index + module maps), fan-out scan, read-only |
| ops-engineer | sonnet | K8s/OpenShift/CI; offline oracles; production always human-gated |

Retired as standalone agents (protocols live on as skills): task-planner,
plan-checker, test-engineer, debugger, retro-analyst.

## Skill loading

`Load forge-x` means `Read .claude/skills/forge-x/SKILL.md`. The conductor lists every
required SKILL.md path in each dispatch; executors load only what the dispatch names.
Max 2 stack skills per dispatch.

| Agent | always | on dispatch |
|-------|--------|-------------|
| conductor | forge-handoff | — |
| spec-analyst | forge-discover, forge-write-spec | forge-plan-tasks, forge-retro, stack-* |
| implementer | forge-tdd, forge-git, forge-handoff | forge-test-cases, forge-debug (recovery), stack-* |
| code-reviewer | forge-review | forge-test-cases, stack-* |
| codebase-mapper | forge-map-codebase | — |
| ops-engineer | forge-git | stack-k8s-openshift |

## State

After every phase transition and at every checkpoint, update
`.forge/state/HANDOFF.json` (change, projection, phase, current plan/task, completed
tasks w/ commit hashes, pending_gate ∈ {"spec", null}, blockers, next_action).
`/status` renders it. Any session must be resumable from HANDOFF.json + `git log` alone.

## Hooks Are Law

`settings.json` hooks are the enforcement layer: dangerous-command blocklist,
commit-message discipline, path-policy (Edit/Write scopes — note: agents with Bash can
technically bypass this; it is a tripwire, not a guarantee), post-edit quality
(2-strike), test-gate on Stop (skips when HEAD unchanged + worktree clean), and
notification. When a hook blocks: fix and retry, never bypass. 3rd identical block →
BLOCKED.

## Worklog

- fast: one line in `.forge/knowledge/wall-clock.md`.
- standard/high-risk: one `notes.md` per phase at
  `.worklog/{yyyymm}/{change}/phase-{n}-{label}/` — sources, findings, decisions with
  rationale and rejected alternatives. The conductor verifies it exists before ship.
- Deliverables live in `.forge/changes/{change}/`; evidence lives in the worklog.

## Commands

`/forge <task> [--fast|--standard|--high-risk] [--spike]` (entry + resume) ·
`/status` · `/gate <verb>` (requirement confirmation; `hold` = emergency brake) ·
`/amend <what>` · `/pause` · `/resume` · `/retro`.

## Communication & Output Style

User-facing output follows `.claude/output-styles/i-have-adhd.md` (set as
`outputStyle` in settings): answer first, numbered steps, no filler, one concrete next
action, visible wins. Subagent replies follow the status contract instead.
Communicate in the user's language (zh-TW expected); technical terms may stay English.

## Precedence (cite, don't judge)

1. Safety: `settings.json` deny rules + hook blocks
2. This CLAUDE.md
3. Human decisions (`/gate`, exact-operation approvals)
4. Task-specific dispatch instructions
5. Style preferences

Same level conflict: the narrower rule wins; still tied → ask the user.

---
2026-07-03 A-Team origin · 2026-07-27 living-fork simplification ·
2026-08-20 risk-projection rewrite: one human gate + autonomous run, 5-agent roster,
single-authority CLAUDE.md, i-have-adhd output style, layered codebase maps
