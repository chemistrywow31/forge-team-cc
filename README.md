# Forge Team CC — Deployment & Onboarding

Claude Code exclusive edition of the Forge engineering team (Mode A, cloud). All operating
rules live in `CLAUDE.md` — this file covers deployment and how to start work; it references
rules, never restates them.

**2026-07-27 (living fork)**: process simplified per the owner-approved health check — 3 lanes
(quick/standard/large, + spike modifier), 2 human gates on standard (spec, ship), one plan =
one implementer dispatch with implementer-authored RED tests, HANDOFF.json as the single state
file, lane-scaled worklog, a Stop-hook test gate that skips when nothing changed, and
notify.sh bound by default.

## Deploy

1. Copy the CONTENTS of this directory into the target project root:
   `CLAUDE.md` at root, `.claude/` and `hooks/` alongside. (`.forge/` and `.worklog/` are
   created by the team at runtime — nothing to copy.)
2. Make hooks executable: `chmod +x hooks/*.sh`.
3. Ensure the target repo is git-initialized (atomic-commit discipline requires it).
4. Pick your notification channel: default is a terminal bell; for push, set
   `FORGE_NTFY_TOPIC=<your-topic>` in the environment (`hooks/notify.sh` uses ntfy.sh).
5. Start `claude` in the project root and run the First-Use Verification checklist in
   `CLAUDE.md` (6 items) before real work.

## How to Work: /forge Is the Only Entry

- **Always enter through `/forge <task>`** — the main session becomes the conductor. Bare
  `/forge` resumes from `.forge/state/HANDOFF.json`.
- **Your interface is the 7 commands**: `/forge` `/status` `/gate` `/amend` `/pause`
  `/resume` `/retro`. `/gate` is the only decision verb — each gate prints its legal verbs.
- **Gates are batched and few**: standard lane = spec gate + ship gate (the full UAT
  checklist arrives in ONE message; answer it in one reply). A plan gate opens only when
  plan-checker raises concerns. Answer gates promptly — parked gates were the #1 calendar
  cost in measured runs (one UAT gate sat 5 days).
- **Never invoke the 17 internal skills directly** (`forge-*`, `stack-*`). They are agent
  material; the conductor passes their paths in each dispatch per the loading table in
  CLAUDE.md. Calling them by hand bypasses the loading discipline.

## Starting a Standard or Large Task — the Opening Moves

1. **Map first**: on an existing codebase, have the conductor dispatch codebase-mapper to
   produce `.forge/knowledge/codebase-map.md` before planning. Plan quality depends on it.
2. **Open with one sentence, not a full spec**: `/forge <one-line goal>`. spec-analyst
   interviews you in ONE batched message (all topics, grouped) — answer inline in one or two
   replies.
3. **Unknowns dominate? Spike first**: `--spike` runs a throwaway worktree spike (spike code
   never merges); its conclusions feed the spec. The costliest failure is a spec built on
   wrong assumptions.
4. **Invest where it pays** — front-load your attention:
   - Spec gate: heaviest. Read every requirement id and Given/When/Then. Specs win later.
   - Milestone slicing (large lane): heavy (see below).
   - Plan + build + review: run unattended — plan-checker, hooks, and tests carry it; you are
     only pulled in if plan-checker objects or something goes BLOCKED.
   - Ship gate: one sitting — UAT checklist top-to-bottom, riskiest first.
5. **Mid-build changes go through `/amend`** — never ask an implementer to "just change it";
   diff-vs-spec review will flag it.
6. **Interrupt freely**: `/pause` = finish current task, commit, flush HANDOFF, exit with
   zero loss. New session: bare `/forge` continues from HANDOFF (never rely on session
   resume — forbidden by design; fresh agent + HANDOFF is the supported path).
7. **Ship, then `/retro` when it earned one**: retro is on-demand — worth it after large or
   surprising changes; skip it for routine ships.

## Very Large Projects: You Slice Milestones, the Team Slices Tasks

Granularity has three layers with different owners — do not hand-decompose tasks:

| Layer | Owner | Your role |
|-------|-------|-----------|
| Milestones (week-scale) | you + spec-analyst, during discovery | The ONE decomposition you personally own. Each milestone must be a vertical, independently UAT-able slice (runnable end-to-end) — never a horizontal layer like "all DB schemas first". |
| Tasks (10–45 min, ≤8 files, one verify command) | task-planner, automatically | Approved implicitly at plan-check; you see a summary as build starts. |
| Unknowns | spike | Decide spike-vs-spec at intake. |

**Spec only the FIRST milestone in detail.** Later milestones stay as coarse outlines
(one paragraph + acceptance direction) in the proposal; refine each one with what the
previous milestone's UAT taught you. Delta specs exist exactly for this — fully detailing
milestone 4 on day 1 guarantees rework.

Each milestone then runs the standard pipeline (spec → gate → plan → build → review → ship),
per CLAUDE.md.

## Notifications (bound by default)

`hooks/notify.sh` is bound to the `Notification` hook event in `.claude/settings.json` —
you get pinged when a gate opens or input is needed. Default channel: terminal bell. Push:
set `FORGE_NTFY_TOPIC` (ntfy.sh). The script never blocks anything; every failure exits 0.

## Optional: context heartbeat (ctx-warn.sh)

`hooks/ctx-warn.sh` warns at 35%/25% remaining context. To install: bind it as a `PostToolUse`
hook in `.claude/settings.json` and configure a statusline that writes remaining-% to the tmp
file the script reads (see script header comments). Ships unbound.

## Mode B (local models) switch

1. Serve a local model exposing `/v1/messages` (llama.cpp recent builds; direct llama-server,
   not via llama-swap).
2. `export ANTHROPIC_BASE_URL="http://127.0.0.1:8081"` and a dummy `ANTHROPIC_API_KEY`.
3. Delete the `model:` line from ALL files in `.claude/agents/` — verify with
   `grep -l "^model:" .claude/agents/*.md` returning nothing (a leftover field silently
   routes that agent to cloud: data leaves the machine).
4. Known limits: single global model (no per-agent routing), tool-search disabled,
   cross-family review unavailable — review gates weaken; prefer human review on
   standard/large.
5. **The full Spike (canonical blueprint §15 Step 0) is a hard precondition again** —
   tool-call canary + gate catch-rate measurement before trusting the pipeline.

## Known limitations

- `hooks/path-policy-check.sh` resolves the acting agent from hook stdin: subagent (Task)
  calls carry `agent_type`; a main-session call carries none and maps to `conductor` (full
  write scope — the quick lane requires it). An unknown agent name hits `default` (deny).
  Files outside the project root are exempt — their own repo's policy applies. Per-agent
  enforcement strength depends on the harness surfacing agent identity.
- The Stop-hook test gate (`hooks/test-gate.sh`) skips only when HEAD is unchanged AND the
  worktree is clean (excluding `.forge/`/`.worklog/`); a dirty tree always re-runs the
  deduplicated verify list.

## Living fork (replaces the old Regeneration path)

Owner ruling 2026-07-27: this tree is the canonical version — fix defects and evolve the
process HERE. The T-Team blueprint docs (`forge-team-blueprint.md`, `forge-team-opencode.md`,
`forge-team-claude-code.md`, 2026-07-03) are historical reference only.

Generated by A-Team on 2026-07-03 · Living fork since 2026-07-27
