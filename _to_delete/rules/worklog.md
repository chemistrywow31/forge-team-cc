---
name: Worklog
description: Forge changes keep lane-scaled evidence under .worklog — one notes.md per phase on standard, the three-file chain on large — distinct from the .forge artifact store
---

# Worklog

## Applicability

- Applies to: the conductor (main session) and every dispatched subagent that produces or reads change evidence.
- Note: subagents do not read this file (they do not load CLAUDE.md or `rules/`). The conductor enforces this rule by placing worklog paths in every dispatch and verifying completeness at gates.

## Rule Content

### Evidence Scales With the Lane

- **quick lane**: no worklog folder. One line to `.forge/knowledge/wall-clock.md` (what, where, verify result).
- **standard lane**: one `notes.md` per phase at `.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/notes.md`. It must contain, inline: the sources consulted (paths/URLs/user statements), the findings derived from them, and every decision with its rationale and rejected alternatives. A decision with no stated evidence is a violation regardless of file count.
- **large lane**: the full three-file chain per phase — `references.md` → `findings.md` → `decisions.md` — each finding tracing to a reference, each decision tracing to findings.

`{change-name}` and every label are kebab-case; `{yyyymm}` is the month the change started.

### Worklog Versus the .forge Artifact Store

Keep the two stores separate:
- `.forge/changes/{name}/` holds deliverables — spec-delta, design, plans, test-cases, UAT scripts.
- `.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/` holds evidence — why each deliverable took the shape it did.

Writing deliverables into the worklog, or reasoning-only notes into `.forge/changes/`, is a violation.

### Creation Timing

The conductor creates the change's worklog directory structure before dispatching any phase work for that change. Each subagent writes to its phase folder during execution; the conductor verifies the phase's evidence file(s) are present and populated before every human gate and at ship.

### Worklog As Context Offload

Once information is written to the worklog, no agent retains it in context. Downstream dispatches pass worklog paths (per `context-management.md`), never inline content. On resume, the fresh session reads `.forge/state/HANDOFF.json` plus the latest phase worklog to restore state.

## Violation Determination

- A standard/large change completes a phase with no corresponding phase folder → Violation.
- A standard-lane phase folder lacks a populated `notes.md`; a large-lane phase folder is missing any of `references.md`, `findings.md`, `decisions.md` → Violation.
- A recorded decision has no traceable evidence (no source, no finding) → Violation.
- A deliverable (spec, plan, test-cases) is written into the worklog instead of `.forge/changes/{name}/` → Violation.
- The conductor announces a gate before verifying the phase's evidence file(s) → Violation.
- Any worklog directory or file name is not kebab-case → Violation.

## Exceptions

- A phase that only collects input and makes no design choice may record `No decisions made in this phase — input collection only.` in its evidence file.
- The quick lane logs one line to `.forge/knowledge/wall-clock.md` instead of a phase folder.

Tradeoff: the standard lane's single notes.md gives up the machine-checkable three-file chain in exchange for roughly a third of the writing overhead per phase; the large lane keeps the full chain because milestone-scale changes are where audit trails have actually been consulted.
