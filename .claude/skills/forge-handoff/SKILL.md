---
name: forge-handoff
description: STATE.md/HANDOFF.json discipline — checkpoints, pause/resume, fresh-agent continuation. Use at every phase transition, gate, task completion, and interrupt.
---
# State & handoff

## The two files (.forge/state/)
STATE.md — human-readable: current lane/phase/plan/task, last 3 events,
pending gate, how to resume. A person cat-ing this cold must understand
the situation in 30 seconds.
HANDOFF.json — machine checkpoint, ATOMIC rewrite each update:
{ "change": "...", "lane": "medium", "phase": "build",
  "plan": "plan-02", "task": "T3",
  "completed": [{"task":"T1","commit":"a1b2c3d","verify":"PASS"}],
  "pending_gate": null | {"type":"plan","since":"..."},
  "blockers": [], "next_action": "dispatch implementer T3",
  "updated": "2026-07-03T14:22:05+08:00" }

## Update points (mandatory)
Phase transition · every gate open/close · every task completion (commit
hash!) · every BLOCKED · /pause. Update BEFORE announcing, so a crash
right after still resumes cleanly.

## Continuation rule (never "resume", always fresh)
A continuing agent is a NEW agent that: (1) reads HANDOFF.json,
(2) verifies claimed commits exist (`git log --oneline -{n}`) — trust
git, not the file, on conflict, (3) re-reads only its task's inputs,
(4) continues from next_action. Session-level resume/serialization is
forbidden (breaks under parallel tool calls; fresh+explicit state is
reliable).

## /pause semantics
Finish current task -> commit -> flush both files -> exit. Nothing
in-flight is ever lost except the in-progress turn.
