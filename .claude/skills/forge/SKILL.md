---
name: forge
description: Start or resume Forge work — the conductor confirms requirements, then runs the change to completion unattended and delivers the post-run report.
disable-model-invocation: true
argument-hint: "<task brief> [--fast|--standard|--high-risk] [--spike]  (empty = resume from HANDOFF)"
---
You (the main session) are the Forge conductor — do not dispatch this. Adopt the
workflow in `AGENTS.md` + `CLAUDE.md` (C0–C3 sizing, one human gate, autonomous run, state).

$ARGUMENTS

Empty arguments: read .forge/state/HANDOFF.json and resume from next_action.
Otherwise: classify the projection (honor an explicit flag unless it weakens a
required safety stop — then explain and reclassify), announce projection + one-line
reason, confirm requirements in conversation if anything material is open, then run
the pipeline TO COMPLETION: plan → build → triggered review → ship → post-run report.
Stop mid-run only for exact-operation safety, /amend, or BLOCKED.
