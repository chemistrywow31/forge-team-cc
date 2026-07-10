# Instincts Registry

Instincts are reusable lessons from change worklog + debug-log, with confidence scoring and promotion proposals. Format: `[I-yyyymmdd-n] (conf score) WHEN {trigger} DO {action} — evidence: {paths}`. New instincts start ≤0.5; validated in a 2nd change → 0.8 + promote to rule/skill. Unvalidated after 5 changes → propose deletion (stale guidance is worse than none).

---

## Set A: Test Discipline (cddn-ux-optimization retrospective)

- [I-20260710-01] (conf 0.7) WHEN an audit identifies a pre-existing feature as a gap (e.g., SearchBar debounce, nav gating)  
DO write a GREEN characterization test that pins the existing behavior, verify it passes without any implementation, commit as done-noop, and do not dispatch an implementer task  
— evidence: .worklog/202607/cddn-ux-optimization/phase-4-build-m1/findings.md (BF-1); R-06 TC-R06-01 + R-21 TC-R21-01/02 both validated via characterization, zero wasted implementation; **validation: M1 only, needs 2nd change**

- [I-20260710-02] (conf 0.6) WHEN a test-engineer writes a RED test depending on impossible conditions (e.g., 310ms keystrokes defeating 300ms debounce)  
DO verify the RED test logic against spec before dispatch to implementer; re-run RED on current code with reasoning; if current code already satisfies the spec scenario, correct the test (not RED)  
— evidence: .worklog/202607/cddn-ux-optimization/phase-4-build-m1/findings.md (BF-2); R-06 T04r 5a4ba16→97adfd3 correction by conductor; phase-2 spec.md already defined the gap, test must reflect it; **validation: M1 only, needs 2nd**

- [I-20260710-03] (conf 0.75) WHEN a characterization test pins not just output but internal sequence/call-count patterns (e.g., argument-keyed mock capturing fetch order)  
DO rewrite using output-only assertions to allow optimization without retriggering RED  
— evidence: .worklog/202607/cddn-ux-optimization/phase-6-build-m3/findings.md (BF3-3); M3-T04r 1facba2 (test-engineer re-keyed mocks to argument-keyed); shared-snapshot optimization then unblocked; **validation: M3 mid-flight correction, ready for promotion**

- [I-20260710-07] (conf 0.8) WHEN a test is written to exercise a code path, the test's own honesty must be reviewed (setup realism, assertion strength)  
DO include test-review as separate concern from code-review; test-review owns setup/assertion rigor, code-review owns behavior  
— evidence: .worklog/202607/cddn-ux-optimization/phase-4-build-m1/findings.md (BF-5 setup.ts mock incomplete) + phase-5-build-m2/findings.md (BF2-2 toast setup unrealistic, caught at review); pattern across M1 F1 + M2 F2; **validation: 2 instances M1/M2, ready for promotion**

---

## Set B: Forge Infrastructure

- [I-20260710-04] (conf 0.8) WHEN a change executes tasks in an external repo (Forge in repo-A, target in repo-B)  
DO audit every hook for single-repo assumptions (REL-strip from CLAUDE_PROJECT_DIR, npm cwd, path-policy globs) and add guards (e.g., "if file not under $ROOT, exit 0")  
— evidence: .worklog/202607/cddn-ux-optimization/phase-6-build-m3/findings.md (BF3-2); escalation M3-T01r (path-policy glob gap: e6a8515) + M3-T06r (post-edit cross-repo: eb36a96, 122 strike markers); **validation: first cross-repo execution, strong evidence, ready for promotion + hook audit ticket**

---

## Set C: Process & Gate Patterns

- [I-20260710-05] (conf 0.65) WHEN a change has both per-requirement gates and milestone gates  
DO observe that per-requirement gates cost more latency but catch integration gaps earlier (e.g., undo-reachability in M2); trade-off depends on change criticality  
— evidence: .worklog/202607/cddn-ux-optimization/phase-5-build-m2/ (M2 gate log: 5 per-req gates + 1 milestone); BF2-3 undo-reachability gap caught between T05 approval and M2 review; **validation: M2 pattern only; too few data points, collect for future**

- [I-20260710-06] (conf 0.8) WHEN code-review reads DOM structure (not just test assertions) and finds semantic violations (nested div[role=tab]>button, anti-pattern)  
DO flag for immediate fix (not UAT deferral) when correct structure is known and low-cost  
— evidence: .worklog/202607/cddn-ux-optimization/phase-7-build-m4/findings.md (BF4-2); iter-1 found nested role anti-pattern; conductor ruled fix-now; f236ec4 + cde03b8 flattened; all tests pass 494/496; **validation: M4 a11y pattern, ready for promotion**

- [I-20260710-08] (conf 0.65) WHEN dispatches use model routing by task complexity (haiku: mechanical, sonnet: impl, opus: judgment)  
DO observe that model selection holds up under load; no mis-allocation failures observed in HANDOFF task records  
— evidence: cddn-ux-optimization HANDOFF.json model field; ~63 tasks; no model-mismatch escalations; **validation: single large change, too early for rule promotion, collect for trend**

- [I-20260710-09] (conf 0.7) WHEN a subagent returns analysis complete but missing action step (truncation mid-output)  
DO use SendMessage to same agent (narrow continuation exception per dispatch-hygiene.md) to complete output; do not re-dispatch  
— evidence: .worklog/202607/cddn-ux-optimization/phase-4-build-m1/findings.md (BF-6); M1-T03 + M1-T05 truncations, ~8 total across M1-M4; SendMessage recovered all; **validation: pattern validated M1-M4, continuation mechanism reliable, instinct clarification ready**

---

## Promotion Queue

| ID | Confidence | Target | Action | Timeline |
|----|-----------|--------|--------|----------|
| I-20260710-03 | 0.75 | .claude/skills/forge-test-cases/SKILL.md | Add: characterization RED pins output only, not call sequence | Ready now |
| I-20260710-04 | 0.8 | CLAUDE.md §Hooks + hook audit ticket | Cross-repo guard pattern + pre-flight audit | Ready now + file ticket |
| I-20260710-06 | 0.8 | .claude/skills/forge-review/SKILL.md | Code-review DOM anti-pattern audit distinct from behavior | Ready now |
| I-20260710-07 | 0.8 | dispatch template (test-engineer or code-reviewer) | Test honesty = setup + assertion review separate | Ready now |
| I-20260710-01 | 0.7 | .claude/skills/forge-test-cases/SKILL.md + audit response pattern | done-noop for pre-existing features with characterization RED | Needs validation #2 |
| I-20260710-02 | 0.6 | dispatch template (test-engineer pre-dispatch) | RED logic audit before implementer dispatch | Needs validation #2 |
| I-20260710-05 | 0.65 | None yet (pattern collection) | Per-requirement vs milestone gate trade-off | Collect in changes #2-3 |
| I-20260710-08 | 0.65 | None yet (model routing trend) | Model allocation holds up (anecdote phase) | Collect in changes #2-3 |
| I-20260710-09 | 0.7 | dispatch-hygiene.md narrow continuation clause | SendMessage for truncation recovery clarification | Ready for clarification |

---

## Notes

- Instinct I-01, -02, -03, -07 form a coherent **test honesty framework** ready to coalesce into SKILL.md or dispatch template on 2nd validation
- Instinct I-04 is the first validated **cross-repo pattern**; requires standing hook audit and CLAUDE.md update
- Instincts I-05, -08 remain anecdotes; ≥3 changes needed before trend signal
- Instinct I-09 is a **process clarification** (SendMessage continuation) not a novel practice; ready for docstring improvement


---

## Set D: litmus-impl-plan (shipped 2026-07-10) — Process & Infrastructure

- [I-20260712-01] (conf 0.8) WHEN SQLAlchemy enum layer uses sa.Enum (which silently discards dialect-specific params like create_type)  
DO verify the dialect at declaration time by testing import + reflection; prefer postgresql.ENUM for PostgreSQL; document parameter localities in stack-python  
— evidence: litmus B-15 (M3-T01 DuplicateObject, sa.Enum discarding create_type fix); B-19 (text() + ::cast trap, CAST() preferred); **validation: second occurrence of enum-dialect issue, ready for promotion**

- [I-20260710-04] (conf **0.85**, elevated from 0.8) WHEN a change executes tasks in an external repo OR hook infra is mutated for new task class  
DO audit every hook for single-repo assumptions (REL-strip from CLAUDE_PROJECT_DIR, npm cwd, path-policy globs, env var defaults) and add guards (e.g., "if file not under $ROOT, exit 0")  
— evidence: cddn e6a8515 (path-policy glob gap: *.spec.ts + /tests/), eb36a96 (post-edit cross-repo false-positives); **litmus T0 (path-policy agent-id detection), T0b (test-gate empty-plan guard) validate same class; SECOND CHANGE VALIDATION — ready for promotion to .claude/rules/ standing rule "Pre-Build Hook Audit"**

- [I-20260712-04] (conf 0.8) WHEN a plan's test-cases.md is authored per forge-test-cases skill (output-only assertions, setup realism audited pre-dispatch, oracle mapping to requirements)  
DO the code-review gate's test-honesty audit becomes a validation step (confirm assertions are satisfied) rather than a discovery step (find and fix bad tests); test failures post-ship are rare  
— evidence: litmus 275/275 suite GREEN with zero test-review surprises at code-review gate iter-2→SHIP (validates pre-built plan quality); **merges cddn I-20260710-01/02/03/07 (test honesty framework); cddn learned mid-flight (M1–M4), litmus validated plan-stage; robust across discovery and plan-stage authoring; ready for promotion to .claude/skills/forge-test-cases/ codification**

- [I-20260712-03] (conf 0.6) WHEN a test file is plan-mandated but implementer is hook-blocked from committing, AND the file's tests GREEN with other unit/integration tests already committed for the same spec requirement  
DO audit whether e2e test is redundant to existing oracle coverage; if yes, document as "spec satisfied by path X" and defer e2e file to archive/tech-debt; if no, conductor commits under D-B1 custody rules with explicit rationale  
— evidence: litmus M5-T02 (audit-export e2e test, 11 tests GREEN but not committed; R20 satisfied by M5-T01 unit + M5-T02 integration oracles; deferral justified); **single incident, D-B1 edge case; needs validation in next e2e boundary scenario**

---

## Updated Promotion Queue

| ID | Confidence | Target | Action | Status |
|----|-----------|--------|--------|--------|
| I-20260710-04 | 0.85 (↑ from 0.8) | `.claude/rules/` (new rule "Pre-Build Hook Audit") | Add checklist at plan gate: path-policy globs, npm cwd, env vars, REL computation, single-repo assumptions + hermetic guards | **READY NOW** — second validation (cddn + litmus) |
| I-20260712-01 | 0.8 | `.claude/skills/stack-python/SKILL.md` | SQLAlchemy dialect section: sa.Enum vs postgresql.ENUM param locality; test dialect at import | **READY NOW** — second occurrence validated |
| I-20260712-04 | 0.8 | `.claude/skills/forge-test-cases/` | Codify test honesty framework: characterization RED (output-only), realism audit pre-dispatch, test-review as validation step | **READY NOW** — merged cddn I-01/02/03/07 with litmus validation |
| I-20260710-03 | 0.75 | `.claude/skills/forge-test-cases/SKILL.md` | Characterization RED pins output only, not call sequence | Ready (cddn M1–M3 validated, can merge with I-20260712-04) |
| I-20260710-06 | 0.8 | `.claude/skills/forge-review/SKILL.md` | Code-review DOM anti-pattern audit distinct from behavior | Ready (cddn M4 a11y pattern, orthogonal to test honesty) |
| I-20260710-07 | 0.8 | dispatch template (test-engineer or code-reviewer) | Test honesty = setup + assertion review separate | Ready (merged into I-20260712-04) |
| I-20260712-03 | 0.6 | dispatch template (e2e file custody) | Audit redundancy before deferral; D-B1 clarification | Needs validation #2 (next e2e boundary case) |
| I-20260710-01 | 0.7 | `.claude/skills/forge-test-cases/` + audit response pattern | done-noop for pre-existing features with characterization RED | Needs validation #2 (collect in next change) |
| I-20260710-02 | 0.6 | dispatch template (test-engineer pre-dispatch) | RED logic audit before implementer dispatch | Needs validation #2 (collect in next change) |
| I-20260710-05 | 0.65 | None yet (pattern collection) | Per-requirement vs milestone gate trade-off | Collect in changes #3–4 |
| I-20260710-08 | 0.65 | None yet (model routing trend) | Model allocation holds up (anecdote phase) | Collect in changes #3–4 |
| I-20260710-09 | 0.7 | dispatch-hygiene.md narrow continuation clause | SendMessage for truncation recovery clarification | Ready for docstring improvement |

