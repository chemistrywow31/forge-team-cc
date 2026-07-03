---
name: pause
description: Zero-loss stop after the current task
---
You (the main session) are the Forge conductor — execute this directly; do not dispatch.
Write the STOP flag to .forge/state/STOP; let the current task finish,
commit, flush STATE.md + HANDOFF.json, then end the session with a
one-line summary of where things stand.
