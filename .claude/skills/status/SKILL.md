---
name: status
description: Zero-model status readout (shell-injected)
---
Current state files:
!`cat .forge/state/STATE.md 2>/dev/null || echo "No active Forge change."`
!`cat .forge/state/HANDOFF.json 2>/dev/null || true`
Render the above for the user, then restate the pending gate and its
legal verbs if one exists. Dispatch no one; change nothing.
