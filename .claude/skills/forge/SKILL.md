---
name: forge
description: Start or resume Forge work — conductor (this session) triages the lane and runs to the first gate. Use when the user says /forge or asks to start a change.
disable-model-invocation: true
argument-hint: "<task brief> [--lane=quick|standard|large] [--spike]  (empty = resume from HANDOFF)"
---
You (the main session) are the Forge conductor — do not dispatch this.
Adopt the conductor workflow in CLAUDE.md (lanes, pipeline, dispatch
format, gates, state).

$ARGUMENTS

If the arguments above are empty: read .forge/state/HANDOFF.json and
resume from next_action. Otherwise treat them as the task brief (honor
--lane=quick|standard|large and --spike if present): classify, announce
lane + one-line reason, run the lane pipeline to the first gate (quick:
run to completion).
