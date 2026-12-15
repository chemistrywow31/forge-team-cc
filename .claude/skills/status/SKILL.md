---
name: status
description: Zero-model status readout (shell-injected)
---
Current checkpoint:
!`cat .forge/state/HANDOFF.json 2>/dev/null || echo "No active Forge change."`
Render the above human-readably (change, projection, phase, current plan/task,
completed count, pending gate, next_action), then restate the pending
gate and its legal verbs if one exists. Dispatch no one; change nothing.
