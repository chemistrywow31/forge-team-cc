---
name: Worklog
description: Every Forge change keeps a three-file evidence chain under .worklog, distinct from the .forge artifact store
---

# Worklog

## Applicability

- Applies to: the conductor (main session) and every dispatched subagent that produces or reads change evidence.
- Note: subagents do not read this file (they do not load CLAUDE.md or `rules/`). The conductor enforces this rule by placing worklog paths in every dispatch and verifying completeness at gates.

## Rule Content

### Every Change Has a Worklog

Every Forge change must maintain a worklog under `.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/`, where `{change-name}` and every label are kebab-case and `{yyyymm}` is the month the change started. The worklog records the reasoning trail; it is not the deliverable store.

### Worklog Versus the .forge Artifact Store

Keep the two stores separate:
- `.forge/changes/{name}/` holds deliverables — spec-delta, design, plans, test-cases, UAT scripts.
- `.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/` holds evidence — why each deliverable took the shape it did.

Writing deliverables into the worklog, or reasoning-only notes into `.forge/changes/`, is a violation.

### Three-File Evidence Chain Per Phase

Each phase folder must contain exactly these three core files, forming the chain `references -> findings -> decisions`:
- `references.md` — every source consulted (spec paths, `codebase-map.md`, external URLs, user statements). When no external source exists for a topic, state `No established reference found for {topic}.`
- `findings.md` — analysis derived from references; each finding traces back to at least one `references.md` entry.
- `decisions.md` — each decision with its rationale, the alternatives rejected, and the supporting `findings.md`/`references.md` pointers. A decision with no traceable evidence is a violation.

### Creation Timing

The conductor creates the change's worklog directory structure before dispatching any phase work for that change. Each subagent writes to its phase folder during execution; the conductor verifies all three files are present and populated before every human gate and at the ship-and-learn step.

### Worklog As Context Offload

Once information is written to the worklog, no agent retains it in context. Downstream dispatches pass worklog paths (per `context-management.md`), never inline content. On resume, the fresh session reads `.forge/state/HANDOFF.json` plus the latest phase worklog to restore state.

## Violation Determination

- A change completes a phase with no corresponding `.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/` directory → Violation.
- A phase folder is missing any of `references.md`, `findings.md`, `decisions.md` → Violation.
- `decisions.md` records a decision with no reference to findings or references → Violation.
- `findings.md` records a finding with no source in `references.md` → Violation.
- A deliverable (spec, plan, test-cases) is written into the worklog instead of `.forge/changes/{name}/` → Violation.
- The conductor announces a gate before verifying the phase's three files are present and populated → Violation.
- Any worklog directory or file name is not kebab-case → Violation.

## Exceptions

- A phase that only collects input and makes no design choice may leave `decisions.md` with the single line `No decisions made in this phase — input collection only.`
- The micro lane (main session does the task directly, hooks are the gate) makes no change-level design decision: it logs one line to `.forge/knowledge/wall-clock.md` instead of a full three-file phase folder. Every small/medium/large lane keeps the full triad.
