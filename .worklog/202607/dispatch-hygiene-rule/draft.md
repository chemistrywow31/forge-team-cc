# Draft: .claude/rules/dispatch-hygiene.md (micro-lane task; owner directive 2026-07-04)

Micro-lane note: team-process rule codification requested verbatim by the owner
(「都spawn新的llm 去處理獨立任務 確保上下文乾淨 品質最佳 … 請加入到團隊任務處理方式」).
Implementer copies the block below verbatim to `.claude/rules/dispatch-hygiene.md`.

---8<--- file content starts after this line ---8<---
# Dispatch Hygiene (Fresh-Context Dispatch)

## Applicability

- Applies to: the conductor's dispatch behavior, every lane, every phase. Owner directive (2026-07-04), codified as a standing team rule.

## Rule Content

### Fresh Agent Per Independent Task (the default, always)

Every independent task, every phase transition, and every distinct pipeline step is dispatched to a **newly spawned subagent** with a clean context. Context never travels inside an agent's memory across tasks or phases; it travels through files — worklog, spec-delta, plans — passed as paths (per `context-management.md`). A clean context per task is the quality mechanism, not an optimization: accumulated context degrades instruction-following and leaks stale assumptions.

This extends Operating Rule 7: fresh-agent-plus-HANDOFF is not just the recovery path, it is the **only** dispatch pattern.

### Narrow Continuation Exception

Continuing a previously used agent (SendMessage) is permitted ONLY to repair or clarify that agent's own just-returned output — e.g. a missing STATUS line, a missing declared output file, a malformed artifact — within the same phase and the same dispatch scope. Any new deliverable, any new phase, any new task gets a fresh spawn. When in doubt, spawn fresh.

### Findings Persistence Procedure

The Claude Code harness blocks subagents from writing report-shaped files (verbatim harness message: "Subagents should return findings as text, not write report files. Include this content in your final response instead."). Standing procedure: the dispatch names findings content as a **returned text block** (reply cap raised explicitly in `<constraints>` for exactly this), and the conductor persists it verbatim — with an attribution header naming the authoring agent and dispatch — to the phase folder BEFORE gate verification. All other worklog/artifact files are written by the subagent directly.

## Violation Determination

- New phase work or a new deliverable is sent to a previously used agent via SendMessage → Violation.
- A dispatch depends on an agent's remembered context instead of input file paths → Violation.
- A gate is announced while findings content exists only inside an agent reply, not persisted to the phase folder → Violation.

## Exceptions

- Micro lane: the main session does the work directly (no dispatch exists to hygiene-check).
- The narrow continuation exception above, strictly bounded to same-output repair.

Tradeoff: fresh spawns re-read inputs each time (one extra Read per referenced file, occasionally a re-read of a large source spec); this buys per-task context cleanliness, uniform resumability, and dispatch behavior identical to the documented recovery path — one pattern instead of two.
---8<--- file content ends before this line ---8<---
