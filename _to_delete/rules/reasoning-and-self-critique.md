---
name: Reasoning and Self-Critique
description: Every Forge agent keeps a think gate before acting and an external-oracle critique gate before submitting; agent bodies are editable under the living-fork ruling
---

# Reasoning and Self-Critique

## Applicability

- Applies to: every Forge agent.

## Rule Content

### Living Fork — Agent Bodies Are Editable Here

Owner ruling (2026-07-27): this deployment is the canonical living version. Agent bodies may be edited in place to fix defects or evolve the process; the former verbatim-blueprint clause ("fix canonical docs first, regenerate second") is retired. Notable process changes are recorded in CLAUDE.md's footer history line and README.md.

### The Two-Gate Invariant (what every edit must preserve)

Every agent keeps a **think gate** (read its inputs before acting) and a **critique gate** (its output is checked before it counts). The gates map onto Forge mechanisms as follows:

| Generic gate | Forge think-gate equivalent | Forge critique-gate equivalent |
|--------------|-----------------------------|--------------------------------|
| spec-analyst | interview + proposal discipline before writing spec-delta | 3-dimension self-check on the spec before the human gate |
| task-planner | one-dispatch sizing + verify-command-per-task planning | plan handed to plan-checker (external adversary) |
| plan-checker | reads plan structure before verdict | 8-dimension adversarial gate, evidence line mandatory per dimension |
| implementer | TDD RED run (and, standard lane, written) before GREEN | code-reviewer reviews the diff; hooks are the oracle |
| test-engineer | requirement-coverage read before authoring cases | RED must fail first (external oracle proves the gap) |
| code-reviewer | diff-vs-spec read before triage | evidence-line verdicts; Fix-First triage |
| debugger | reproduce + evidence before hypotheses | ≤3 distinct hypotheses, minimal fix, oracle re-run |

Across all of these, the binding critique is the external oracle (tests/typecheck/lint/build/human gate) per the execution contract EC-3: model self-assessment never stands alone on a standard/large handoff.

### New Agents Follow the Same Pattern

Any agent authored for this team ships with an explicit think step (read inputs before acting) and an external-oracle critique step in its body. The old A-Team full-template sections (`## Reasoning` / `## Self-Critique`) are no longer required — the two-gate invariant is the requirement, not the template.

## Violation Determination

- An agent body edit removes or weakens its think gate or its critique gate → Violation.
- A standard/large handoff rests on a model self-check with no external oracle → Violation (the invariant collapses without EC-3's oracle).
- A new agent ships without both gates in its body → Violation.

## Exceptions

- None.

Tradeoff: editable bodies trade blueprint fidelity for iteration speed; the two-gate invariant plus external oracles carry the quality load that verbatim fidelity used to.
