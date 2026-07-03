---
name: amend
description: Open a spec amendment during build
---
Dispatch this to the spec-analyst subagent (Task tool), passing the arguments below.
Amendment request: $ARGUMENTS
Follow forge-write-spec amendment mode: append an `## AMENDED {date}`
delta + impact note (which plan tasks become invalid), then hand to
conductor to open the amendment mini-gate.
