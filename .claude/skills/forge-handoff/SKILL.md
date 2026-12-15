---
name: forge-handoff
description: HANDOFF.json checkpoint discipline for standard/high-risk runs — pause/resume and fresh-agent continuation.
---
# State & handoff

## Checkpoint (`.forge/state/HANDOFF.json`)
Atomic rewrite on every update for `standard`/`high-risk` runs (`/status` renders it):
```json
{
  "change": "rate-limit",
  "projection": "standard",
  "phase": "build",
  "plan": "plan.md",
  "task": "T3",
  "completed": [{"task": "T1", "commit": "a1b2c3d", "verify": "PASS"}],
  "pending_gate": null,
  "triggers_fired": [],
  "blockers": [],
  "next_action": "implement T3",
  "updated": "2026-08-20T14:22:05+08:00"
}
```
`pending_gate` is `null` or `{"type": "spec", "since": "..."}`; after confirmation, the
run executes unattended to the post-run report.

## Update points
Phase transition · gate open/close · task completion (commit hash + verify result) ·
approaching ~40% context budget (proactive handoff) · `BLOCKED` · `/pause`. Update BEFORE
announcing so a crash or runner switch still resumes cleanly.

## Continuation rule
Keep the repo-local contract/handoff lightweight (≤60 lines across `HANDOFF.json` +
`brief.md` state). Resume with a fresh agent that: (1) reads `HANDOFF.json`, (2) verifies
`completed[]` commits via `git log` (trust git on conflict), (3) reads only the current
task's inputs, and (4) continues from `next_action`.

## `/pause` semantics
Finish the current task → commit → flush `HANDOFF.json` → exit cleanly.
