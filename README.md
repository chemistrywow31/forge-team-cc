# Forge Team CC — Deployment & Onboarding

Claude Code exclusive edition of the Forge engineering team (Mode A, cloud). All operating
rules live in `CLAUDE.md` — this file covers deployment and how to start work; it references
rules, never restates them.

## Deploy

1. Copy the CONTENTS of this directory into the target project root:
   `CLAUDE.md` at root, `.claude/`, `hooks/`, `.forge/`, `.worklog/` alongside.
2. Make hooks executable: `chmod +x hooks/*.sh`.
3. Ensure the target repo is git-initialized (atomic-commit discipline requires it).
4. Start `claude` in the project root and run the First-Use Verification checklist in
   `CLAUDE.md` (6 items) before real work.

## How to Work: /forge Is the Only Entry

- **Always enter through `/forge <task>`** — there is no `/boss`; the main session becomes
  the conductor. Bare `/forge` resumes from `.forge/state/HANDOFF.json`.
- **Your interface is the 7 commands**: `/forge` `/status` `/gate` `/amend` `/pause`
  `/resume` `/retro`. `/gate` is the only decision verb — each gate prints its legal verbs.
- **Never invoke the other 24 skills directly** (`forge-*`, `stack-*`). They are internal
  agent material; the conductor passes their paths in each dispatch per the loading table in
  CLAUDE.md. Calling them by hand bypasses the loading discipline.

## Starting a Large Task (>1 day) — the Opening Moves

1. **Map first**: on an existing codebase, have the conductor dispatch codebase-mapper to
   produce `.forge/knowledge/codebase-map.md` before planning. Plan quality depends on it.
2. **Bind notifications**: bind `hooks/notify.sh` (below) — large tasks have overnight
   segments; gate/BLOCKED events are the only things you must hear about in real time.
3. **Open with one sentence, not a full spec**: `/forge <one-line goal> --lane=large`.
   spec-analyst interviews you (one focus at a time); feed detail through the interview.
4. **Unknowns dominate? Spike first**: `--lane=exploratory` runs a throwaway spike in a
   worktree (spike code never merges); take the conclusions into a large lane afterwards.
   The costliest failure is a spec built on wrong assumptions.
5. **Invest where it pays** — front-load your attention:
   - Spec gate: heaviest. Read every requirement id and Given/When/Then. Specs win later.
   - Milestone slicing: heavy (see below).
   - Plan gate: medium — scan plan-checker's 8-dimension report for orphan requirements.
   - Build: lightest — the only segment where overnight-autonomous is permitted; external
     oracles (tests/lint/hooks) run the show. Wake up to `/status`.
   - UAT gate: medium — one question at a time, riskiest first.
6. **Mid-build changes go through `/amend`** — never ask an implementer to "just change it";
   diff-vs-spec review will flag it.
7. **Interrupt freely**: `/pause` = finish current task, commit, flush HANDOFF, exit with
   zero loss. New session: bare `/forge` continues from HANDOFF (never rely on session
   resume — forbidden by design; fresh agent + HANDOFF is the supported path).
8. **Ship, then `/retro`**: instincts + wall-clock accounting make the NEXT change faster —
   the only part of this system that gets smarter with use.

## Very Large Projects: You Slice Milestones, the Team Slices Tasks

Granularity has three layers with different owners — do not hand-decompose tasks:

| Layer | Owner | Your role |
|-------|-------|-----------|
| Milestones (week-scale) | you + spec-analyst, during discovery | The ONE decomposition you personally own. Each milestone must be a vertical, independently UAT-able slice (runnable end-to-end) — never a horizontal layer like "all DB schemas first". |
| Tasks (2–15 min, ≤5 files, one verify command) | task-planner, automatically | Approve at the plan gate; don't write tasks yourself. |
| Unknowns | exploratory spike | Decide spike-vs-spec at intake. |

**Spec only the FIRST milestone in detail.** Later milestones stay as coarse outlines
(one paragraph + acceptance direction) in the proposal; refine each one with what the
previous milestone's UAT taught you. Delta specs exist exactly for this — fully detailing
milestone 4 on day 1 guarantees rework.

Each milestone then runs the full medium pipeline (spec → gate → plan → gate → build →
review → UAT), per CLAUDE.md.

## Optional: notify.sh binding

`hooks/notify.sh` (gate/BLOCKED/done notifications, needed for overnight runs) ships unbound.
To bind, add to `.claude/settings.json` under `hooks`:

```json
"Notification": [
  { "matcher": "", "hooks": [{ "type": "command", "command": "hooks/notify.sh" }] }
]
```

and set your channel (ntfy topic or terminal bell) inside the script.

## Optional: context heartbeat (ctx-warn.sh)

`hooks/ctx-warn.sh` warns at 35%/25% remaining context. To install: bind it as a `PostToolUse`
hook in `.claude/settings.json` and configure a statusline that writes remaining-% to the tmp
file the script reads (see script header comments).

## Mode B (local models) switch

1. Serve a local model exposing `/v1/messages` (llama.cpp recent builds; direct llama-server,
   not via llama-swap).
2. `export ANTHROPIC_BASE_URL="http://127.0.0.1:8081"` and a dummy `ANTHROPIC_API_KEY`.
3. Delete the `model:` line from ALL files in `.claude/agents/` — verify with
   `grep -l "^model:" .claude/agents/*.md` returning nothing (a leftover field silently
   routes that agent to cloud: data leaves the machine).
4. Known limits: single global model (no per-agent routing), tool-search disabled,
   cross-family review unavailable — review gates weaken; prefer human review on medium/large.
5. **The full Spike (canonical blueprint §15 Step 0) is a hard precondition again** —
   tool-call canary + gate catch-rate measurement before trusting the pipeline.

## Known limitation

`hooks/path-policy-check.sh` resolves the acting agent from hook stdin; when the harness
supplies no agent field it falls back to the `default` policy (deny) — fail-safe by canonical
design. Per-agent path enforcement strength depends on the harness surfacing agent identity.

## Regeneration

Canonical design: `forge-team-blueprint.md`, `forge-team-opencode.md`,
`forge-team-claude-code.md` (T-Team consultation, 2026-07-03). Fix defects in the canonical
docs first, then regenerate this tree; do not let this tree drift ahead of its sources.

Generated by A-Team on 2026-07-03
