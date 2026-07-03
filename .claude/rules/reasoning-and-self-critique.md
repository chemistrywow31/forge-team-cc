---
name: Reasoning and Self-Critique
description: Forge equivalence version — canonical agent bodies keep their built-in think and critique gates verbatim; future local agents carry the full two-gate template
---

# Reasoning and Self-Critique

## Applicability

- Applies to: every Forge agent. Canonical agents (the 10 shipped from the blueprint) satisfy this rule through built-in mechanisms; locally-authored agents (any agent added later, outside the canonical docs) satisfy it through the full template.

## Rule Content

### Canonical Agent Bodies Are Verbatim — Do Not Retrofit

The 10 shipped agent bodies are copied verbatim from the Forge blueprint and reviewed through two adversarial rounds. They MUST NOT be retrofitted with A-Team's `## Reasoning` or `## Self-Critique` template sections. Bolting external template sections onto these bodies breaks a verified structure and forks it from the canonical source; that is a violation of this rule and of the blueprint-fidelity decision (D4(a)). The `rules/reasoning-and-self-critique.md` requirement's "or an equivalent" clause is satisfied by the equivalence below.

### Equivalence Table — Built-In Gates

Every canonical agent already enforces a think gate (before acting) and a critique gate (before submitting). The generic template maps onto Forge mechanisms as follows:

| Generic gate | Forge think-gate equivalent | Forge critique-gate equivalent |
|--------------|-----------------------------|--------------------------------|
| spec-analyst | interview + proposal discipline before writing spec-delta | 3-dimension self-check on the spec before the human gate |
| task-planner | ≤50% context-budget rule + verify-command-per-task planning | plan handed to plan-checker (external adversary) |
| plan-checker | reads plan structure before verdict | 8-dimension adversarial gate, evidence line mandatory per dimension |
| implementer | TDD RED read before GREEN | code-reviewer reviews the diff; hooks are the oracle |
| test-engineer | requirement-coverage read before authoring cases | RED must fail first (external oracle proves the gap) |
| code-reviewer | diff-vs-spec read before triage | evidence-line verdicts; Fix-First triage |
| debugger | reproduce + evidence before hypotheses | ≤3 distinct hypotheses, minimal fix, oracle re-run |

Across all of these, the binding critique is the external oracle (tests/typecheck/lint/build/human gate) per the execution contract EC-3: model self-assessment never stands alone on a medium/large handoff.

### Future Locally-Authored Agents Carry the Full Template

Any agent authored for this team outside the canonical blueprint must include both structural gates from the A-Team template: a `## Reasoning` section (with `### Knowns`, `### Unknowns`, `### Plan`, `### Risks`) before its `## Workflow`, and a `## Self-Critique` section (with `### Evidence Check`, `### Position Check`, `### Counterexample Check`, `### Completeness Check`, `### Failure Mode Check`) after it. A locally-authored coordinator additionally carries a `## Pre-Dispatch Reasoning` section. These agents have no adversarial-review provenance, so they get the explicit template rather than the equivalence.

## Violation Determination

- A canonical agent body is edited to add a `## Reasoning` or `## Self-Critique` template section → Violation (breaks verbatim fidelity).
- A canonical agent's built-in think or critique gate is removed or weakened → Violation.
- A locally-authored agent lacks `## Reasoning` before `## Workflow`, or `## Self-Critique` after it → Violation.
- A locally-authored coordinator lacks a `## Pre-Dispatch Reasoning` section → Violation.
- A medium/large handoff rests on a model self-check with no external oracle → Violation (the equivalence collapses without EC-3's oracle).

## Exceptions

- The 10 canonical agents are permanently exempt from the template-section requirement; their equivalence is the shipped built-in gates. This exemption does not extend to any agent added later.

Tradeoff: honoring verbatim bodies means the two gates are expressed differently per canonical agent rather than in one uniform template, so a reader must consult this equivalence table to locate each agent's gates; the payoff is zero divergence from the adversarially-verified blueprint, which retrofitting would destroy.
