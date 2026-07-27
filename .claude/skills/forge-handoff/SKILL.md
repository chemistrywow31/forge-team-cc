---
name: forge-handoff
description: HANDOFF.json discipline — the single checkpoint; pause/resume, fresh-agent continuation. Use at every phase transition, gate, task completion, and interrupt.
---
# State & handoff

## The checkpoint (.forge/state/HANDOFF.json — the ONLY state file)
Machine checkpoint, ATOMIC rewrite each update. `/status` renders it for
humans; STATE.md is retired — never write it.
{ "change": "...", "lane": "standard", "phase": "build",
  "plan": "plan-02", "task": "T3",
  "completed": [{"task":"T1","commit":"a1b2c3d","verify":"PASS"}],
  "pending_gate": null | {"type":"spec","since":"..."},
  "blockers": [], "next_action": "dispatch implementer plan-02",
  "updated": "2026-07-27T14:22:05+08:00" }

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
Finish current task -> commit -> flush HANDOFF.json -> exit. Nothing
in-flight is ever lost except the in-progress turn.
