# Dispatch Hygiene (Fresh-Context Dispatch)

## Applicability

- Applies to: the conductor's dispatch behavior, every lane, every phase. Owner directive (2026-07-04), dispatch unit re-scoped by the owner-approved health check (2026-07-27).

## Rule Content

### Fresh Agent Per Dispatch; One Plan Per Build Dispatch

Every dispatch goes to a **newly spawned subagent** with a clean context. Context never travels inside an agent's memory across dispatches; it travels through files — worklog, spec-delta, plans — passed as paths (per `context-management.md`).

The dispatch unit is the deliverable, not the micro-task:
- build: **one plan (2–5 tasks) = one implementer dispatch**, tasks executed in order inside it, one atomic commit per task. Never span two plans in one dispatch; never two build dispatches in parallel (wave=1).
- every other phase: one deliverable (spec set, plan set, review verdict, retro) = one dispatch.

This extends Operating Rule 7: fresh-agent-plus-HANDOFF is not just the recovery path, it is the **only** dispatch pattern. (The former fresh-agent-per-task rule was re-scoped: per-task spawning made the dispatch fixed cost — skill loads + artifact re-reads — dominate build wall-clock; per-plan keeps the isolation while amortizing the cost.)

### Narrow Continuation Exception

Continuing a previously used agent (SendMessage) is permitted ONLY to repair or clarify that agent's own just-returned output — e.g. a missing STATUS line, a missing declared output file, a malformed artifact — within the same phase and the same dispatch scope. Any new deliverable, any new phase, any new plan gets a fresh spawn. When in doubt, spawn fresh.

### Findings Persistence Procedure

The Claude Code harness blocks subagents from writing report-shaped files (verbatim harness message: "Subagents should return findings as text, not write report files. Include this content in your final response instead."). Standing procedure: the dispatch names findings content as a **returned text block** (reply cap raised explicitly in `<constraints>` for exactly this), and the conductor persists it verbatim — with an attribution header naming the authoring agent and dispatch — to the phase folder BEFORE gate verification. All other worklog/artifact files are written by the subagent directly.

## Violation Determination

- New phase work, a new plan, or a new deliverable is sent to a previously used agent via SendMessage → Violation.
- A build dispatch spans more than one plan, or two build dispatches run in parallel → Violation.
- A dispatch depends on an agent's remembered context instead of input file paths → Violation.
- A gate is announced while findings content exists only inside an agent reply, not persisted to the phase folder → Violation.

## Exceptions

- Quick lane: the main session does the work directly (no dispatch exists to hygiene-check).
- The narrow continuation exception above, strictly bounded to same-output repair.

Tradeoff: fresh spawns re-read inputs each time; scoping the unit to one plan instead of one task cuts those re-reads to a third or less while keeping per-dispatch context cleanliness and resume behavior identical to the recovery path.
