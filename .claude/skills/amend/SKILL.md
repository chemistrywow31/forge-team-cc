---
name: amend
description: Open a spec amendment during build
---
Dispatch this to the spec-analyst subagent (Task tool), passing the arguments below.
Amendment request: $ARGUMENTS
Follow forge-write-spec amendment mode: append an `## AMENDED {date}` delta + impact
note (which plan tasks become invalid). The conductor confirms the amendment with the
user in conversation (amendments are user-initiated), refreshes affected plans and
registry rows, then the run continues.
