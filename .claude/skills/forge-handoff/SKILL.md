---
name: forge-handoff
description: HANDOFF.json discipline — the single checkpoint; pause/resume, fresh-agent continuation. Use at every phase transition, task completion, and interrupt.
---
# State & handoff

## The checkpoint (.forge/state/HANDOFF.json — the ONLY state file)
Machine checkpoint, ATOMIC rewrite each update. `/status` renders it for humans.
{ "change": "...", "projection": "standard", "phase": "build",
  "plan": "plan-02", "task": "T3",
  "completed": [{"task":"T1","commit":"a1b2c3d","verify":"PASS"}],
  "pending_gate": null | {"type":"spec","since":"..."},
  "triggers_fired": ["migration"],
  "report_path": null | ".forge/archive/{yyyymm}-{change}/report.md",
  "blockers": [], "next_action": "dispatch implementer plan-02",
  "updated": "2026-08-20T14:22:05+08:00" }
pending_gate type is only ever "spec" (requirement confirmation); everything after
approval runs unattended to the post-run report.

## Update points (mandatory)
Phase transition · gate open/close · every task completion (commit hash!) · every
BLOCKED · /pause. Update BEFORE announcing, so a crash right after still resumes.

## Continuation rule (never "resume", always fresh)
A continuing agent is a NEW agent that: (1) reads HANDOFF.json, (2) verifies claimed
commits via `git log` — trust git on conflict, (3) re-reads only its task's inputs,
(4) continues from next_action. Session-level resume/serialization is forbidden.

## /pause semantics
Finish current task → commit → flush HANDOFF → exit. Nothing in-flight is lost
except the in-progress turn.
