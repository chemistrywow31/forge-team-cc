---
name: resume
description: Continue from the last checkpoint
---
You (the main session) are the Forge conductor — execute this directly; do not dispatch.
Remove .forge/state/STOP if present. Read HANDOFF.json, verify the
completed[] commits exist via git log (git wins on conflict), re-read
only the current task's inputs, continue from next_action.
