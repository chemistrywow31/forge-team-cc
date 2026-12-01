# Forge Team CC — Deployment & Onboarding

Claude Code edition of the Forge engineering team. All process rules live in
`CLAUDE.md` (single authority); this file covers deployment and daily use only.

**Model (2026-08-20)**: one human gate — requirement confirmation — then the run goes
to completion unattended and ends with a post-run report (commits, oracle evidence,
review verdict, UAT checklist for async verification). Risk decides ceremony
(fast / standard / high-risk + triggers), not task size. Output style: i-have-adhd
(answer first, numbered steps, no filler).

## Deploy

1. Copy the CONTENTS of this directory into the target project root: `CLAUDE.md` at
   root, `.claude/` and `hooks/` alongside (`.forge/` and `.worklog/` are created at
   runtime).
2. `chmod +x hooks/*.sh`; ensure the repo is git-initialized.
3. Optional push notify: `export FORGE_NTFY_TOPIC=<topic>` (ntfy.sh; default is a
   terminal bell).
4. Quick verification: `/agents` lists 5 subagents; ask "what are the Forge operating
   rules?" (proves CLAUDE.md loads); have the implementer attempt `git push` (hook
   denies); run one fast task end-to-end.

## Daily use

- Enter through `/forge <one-line goal>` (bare `/forge` resumes from HANDOFF).
- Answer the batched requirement questions in one or two replies — **this
  conversation is the only gate**, so put your attention here: scope edges,
  must-not-change, verification. After you confirm, the team runs plan → build →
  triggered review → ship without you.
- The notify hook is bound to Claude Code's native `Notification` event (for
  example, permission or idle notifications), forwarding `notification_type` and
  `message`. It also accepts `event` / `detail` from explicit callers. Forge
  BLOCKED/completion transitions have no automatic trigger; see the run report
  for business status. `git push` is always yours.
- Read the post-run report top-to-bottom once; walk the UAT checklist async; found a
  problem → `/forge fix …` (regression test guaranteed) or `/amend` if the spec was
  wrong. `/gate hold` is the mid-run emergency brake.
- Brownfield start: `/forge map the codebase` first — the mapper builds the full
  knowledge doc set (`.forge/knowledge/codebase/`: INDEX, ARCHITECTURE, STACK,
  CONVENTIONS, TESTING, INTEGRATIONS, DEPLOYMENT, CONCERNS, module maps). Plan
  quality depends on it; large repos fan out one mapper per dimension.
- Milestone-scale work: you own milestone slicing (vertical, independently
  verifiable); spec only the first milestone in detail. Each milestone runs the
  pipeline; its report lands before the next milestone's confirmation — that
  conversation is your steering point.

## Upgrading from the 2026-07-27 layout

Retired files (their duties moved into CLAUDE.md, the 5 remaining agents, and
skills):

```sh
git rm .claude/agents/task-planner.md .claude/agents/plan-checker.md \
       .claude/agents/test-engineer.md .claude/agents/debugger.md \
       .claude/agents/retro-analyst.md \
       .claude/skills/forge-check-plan/SKILL.md
git rm -r .claude/rules
```

Planning is spec-analyst/conductor work with a built-in 8-point self-check
(`forge-plan-tasks`); debugging is a fresh implementer respawn (`forge-debug`);
the registry belongs to the implementer (`forge-test-cases`); retro is spec-analyst
on demand (`/retro`). Old single-file `codebase-map.md` remains readable until the
first full rescan replaces it with the doc set.

## Known limitations (honest edition)

- `path-policy-check.sh` guards Edit/Write only and resolves the agent from hook
  stdin (`agent_type`; absent = conductor). Agents with Bash can technically write
  via shell — the policy is a tripwire plus review-time evidence, not a hard wall.
- `block-danger.sh` is a blocklist: it stops the common destructive spellings, not
  every possible one. Native permission deny rules in `.claude/settings.json` are
  the harder layer.
- Post-edit quality feedback reports every failed command: first failure uses
  native JSON context, consecutive same-file/same-error failure uses stderr and
  exit 2. Success clears that file's strike; changed errors restart it. This hook
  runs after the edit and cannot undo it.
- The Stop-hook test gate re-runs the active change's deduplicated verify list.
  Its success cache requires unchanged HEAD and a clean worktree, including
  untracked files (excluding `.forge/`, `.worklog/` bookkeeping). Missing/empty
  lists, missing prerequisites, and the recursion guard report `NOT VERIFIED`;
  exit 0 alone is not proof that tests ran. For fast work, the conductor runs
  relevant oracles and links saved command/result/output evidence from the
  wall-clock line. Before archive, the conductor runs and records final verify
  checks; Stop cannot verify an already archived list.
- `ctx-warn.sh` ships unbound (see its header to enable).

Hook regression checks run offline with temporary repositories and stub tools:
`python3 -B -m unittest discover -s tests -p test_hooks.py -v` (requires bash, git,
jq and standard Unix utilities). They neither install packages nor send notifications.

## Codex twin

`../forge-team-codex` is the Codex-native port (its own validators and in-flight M1
streamline change). Process design converges with this repo — risk projection, one
gate + autonomous run, i-have-adhd output, GSD-level knowledge docs; keep the two in
sync at the design level when either evolves.

---
2026-07-03 A-Team origin · 2026-07-27 living-fork simplification ·
2026-08-20 risk-projection rewrite (one gate + autonomous run, 5-agent roster,
i-have-adhd output style, knowledge doc set)
