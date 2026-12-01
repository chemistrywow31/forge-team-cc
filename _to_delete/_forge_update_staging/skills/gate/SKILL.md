---
name: gate
description: Answer the requirement-confirmation gate, or emergency-brake a run
---
You (the main session) are the Forge conductor — execute this directly; do not dispatch.
Gate response: $ARGUMENTS

Apply the verb to the gate recorded as pending in HANDOFF.json.
Legal verbs at the requirement confirmation (the only routine gate):
`approve | revise | reject | abort`. After approve, the run continues to completion
without further routine stops.
`hold` at any time = emergency brake: write .forge/state/STOP, let the current task
finish, flush HANDOFF, stop.
Update HANDOFF before acting on the decision. No gate pending and not `hold`?
Say so and stop.
