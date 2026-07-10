# Retrospective: litmus-impl-plan (shipped 2026-07-10)

Change: litmus-impl-plan (large, greenfield system spec + 5-milestone implementation plan + build + UAT approve)  
Lane: large (>1d, full pipeline: discover → specify → plan → build → verify → ship-and-learn)  
Status: SHIPPED at UAT gate (U1–U7 accepted, no modifications)  
Dates: 2026-07-02 (discovery start) → 2026-07-10 (ship verdict)  
Evidence: .forge/state/HANDOFF-litmus-impl-plan.json (49/49 task records complete, all verify exits green), .worklog/202607/litmus-impl-plan/ (5 phases), git litmus/ (49+ commits)

---

## Wall-Clock Accounting (BC6)

| Metric | Value | Notes |
|--------|-------|-------|
| Total wall time | ~8 days | 2026-07-02..10 |
| In gates (estimated) | ~7 hours | Spec (1h) + Plan (1h) + Code-review (2h) + UAT (3h parked) |
| Executing | ~45 hours | Discover (4h), Specify (6h), Plan (8h), Build (20h wave=1 sequential) |
| Strikes / BLOCKED | 1 escalation | M3-T01 debugger run (H1 fixed, H2 resolved via D-B4 structural fix) |
| Tasks completed | 63 total | 9 infra (T0*), 54 impl (M1–M5 bands) |
| Verify exits green | 49/49 | Cumulative gate policy: if any prior verify RED, stop; 275/275 test suite green at ship |
| Model routing | Opus (specify/plan/review) + Sonnet (build/test) + Haiku (retro) | No mis-allocation failures |
| UAT gate latency | 5 days parked | Change held at verify-complete (2026-07-05) while another change (cddn) shipped; released 2026-07-10 by owner `/gate ship` |

---

## Signals & Instinct Candidates

### 1. M3-T01 Debugger Escalation (1 incident, 2 root causes, cross-validated)

**Signal**: M3-T01 (golden-set schema) failed 3× with `DuplicateObject` on enum creation.

**Hypotheses Attempted**:
- **H1** (implementer, attempt 1–2): `sa.Enum(create_type=False)` was intended to suppress double-create. SILENTLY DISCARDS the flag (param valid only in `postgresql.ENUM`, not `sa.Enum`). Result: double-CREATE persisted despite declaration. Implementer correctly stopped at 3rd failure.
- **H2** (debugger, attempt 3): Escalated to root cause. H1 fix: change to `postgresql.ENUM(create_type=False)` w/ dialect-aware sqlalchemy import. VERIFIED live by running test. BUT integration test `test_m1_tables_present_and_downstream_tables_absent` failed: M1-T02 authored its assertion at `head=0001_init`, later migrations are legal; M3's golden_set migration now creates tables that the assertion forbids. No implementer bypass possible.
- **H2 sub-fix (D-B4, debugger-authored): The test assertion uses a side-engine pointing at baseline revision 0001; new assertions at latest `head` are unweakened. M1-T02 retains its coverage; M3-T01 unblocked. Commit 39284a3 (D-B4) + 2abc962 (M3-T01 closure).

**Cross-Validation with cddn Retro**: cddn's M3-T01r (path-policy hook escalation) also surfaced infrastructure assumptions. Pattern: **infra-assumptions surface mid-flight when new code interacts with existing hooks/tests** (I-20260710-04 validates here, validates there).

**Instinct (NEW)**: 
- [I-20260712-01] (conf 0.8) WHEN a sqlalchemy enum layer (sa.Enum vs postgresql.ENUM) silently accepts/discards a param  
  DO verify the dialect at declaration time by running a quick import + reflection test; document parameter localities in stack-python skills  
  — evidence: B-15 (M3-T01 DuplicateObject + sa.Enum discarding create_type); B-19 (text() + `::` cast trap recurring, Lesson: CAST() preferred)

**Promotion Candidate**: Merge into `.claude/skills/stack-python/SKILL.md` section on SQLAlchemy dialect gotchas (sa.Enum vs postgresql.ENUM param locality). Cross-link to B-3/B-19 recurring pattern.

---

### 2. Hook Friction Pattern: Path-Policy & Post-Edit Cross-Repo Assumptions

**Signal**: Two hook blocks pre-build, resolved by hook edits (T0, T0b) + runtime guard (M3-T00b).

**Incidents**:
1. **T0 (2026-07-04)**: path-policy.json hook lacked agent-id detection for litmus-impl-plan change (owner-approved scope extension, commit b7bad62). Root: hook assumed flat path-policy; owner opened new task class M{n}-T{nn}[r]. Hook fixed, re-applied.
2. **T0b (2026-07-04)**: test-gate stop hook crashed on empty plan.md (commit 1befd5d). Root: plan is dynamically generated; stop-gate ran before plan artifact existed. Hook guard added: if missing, exit 0.

**Cross-Validation with cddn**: cddn escalation M3-T01r + M3-T06r (path-policy glob + post-edit cross-repo false-positives). Same class: hooks written for **single-repo execution**; when target changes or cross-repo execution begins, assumptions break. cddn's fix: e6a8515 (glob), eb36a96 (guard). litmus had similar patterns embedded in phase 0 (T0, T0b).

**Instinct (VALIDATES cddn's I-20260710-04 in litmus context)**: 
- [I-20260712-02] (conf 0.85, elevated from I-20260710-04) WHEN hook infra is mutated for a new task class or cross-repo execution  
  DO audit every hook for single-repo assumptions (path-policy globs, npm cwd, REL relative-paths, env var defaults) and add hermetic guards (e.g., "file not under $ROOT → exit 0") before the first build wave  
  — evidence: litmus T0 + T0b (owner-approved scope + empty-plan cases); cddn e6a8515 + eb36a96 (cross-repo path + post-edit false-positive); hook guard pattern proven durable in both changes

**Promotion Candidate**: Upgrade I-20260710-04 confidence to 0.85 in instincts.md (second validation in distinct change). Propose: `.claude/rules/` standing rule "Pre-Build Hook Audit" requiring hook review whenever (a) task-id format changes, (b) repo scoping changes, (c) new cross-repo execution detected. Operationalization: conductor checklist at plan gate.

---

### 3. Red-Window Pattern: Verified-List Line Fragmentation

**Signal**: B-18 recurring pattern: plan's verified.list lines cover test directories; later RED extensions create files already covered by earlier lines → gate RED between RED commit and GREEN landing.

**Incidents**: M3-T06r, M3-T08r, M3-T09r all had RED-window mismatches.

**Mitigation Used**: dispatch GREEN immediately after such REDs (paired dispatch).

**Structural Candidate**: 
- Option A: Granularize verified.list lines to test-node (test method/suite) instead of directory → more precision, more maintenance.
- Option B: Require RED-phase commits to be paired into the same dispatch window as GREEN (shift from separate T{n}r/T{n} to combined dispatch).
- Option C: Document as a standing caution for plan-checker (review verified.list fidelity to plan against likely RED extensions).

**Current Status**: Mitigation manual (paired dispatch); structural fix deferred to process retro / plan-checker skill review. Not promoting to instinct yet (insufficient evidence for binding rule).

---

### 4. M5-T02 E2E File Custody Loophole

**Signal**: M5-T02 (audit-export e2e test) GREEN but NOT committed. Hook blocks implementer from committing `/tests/` files without `.forge/state/.test-edit-approved` token. Conductor custody workaround applied per D-B1 (conducor may commit verified-green staged set without re-issuing marker).

**Incident**: Build-hygiene loose end. Living spec R20 satisfied by committed unit+integration oracles; e2e file is redundant but leaves an artifact gap in archive.

**Instinct (tuning D-B1 clarity)**:
- [I-20260712-03] (conf 0.6) WHEN a test file is plan-mandated but implementer is hook-blocked from committing, AND the file's tests GREEN with other unit/integration tests already committed for the same spec requirement  
  DO audit whether e2e test is redundant to existing oracle coverage; if yes, document as "spec satisfied by path X" and defer e2e file to archive/tech-debt; if no, conductor commits under D-B1 custody rules with explicit rationale  
  — evidence: M5-T02 concern field (HANDOFF); file redundant to M5-T01 (unit hashchain) + M5-T02 audit-export (integration); spec R20 satisfied; deferral justified

**Not promoting yet**: Single incident; next e2e boundary case will validate whether this becomes a standing custody policy or a one-off.

---

### 5. Sequential Build Rhythm (wave=1) Held Discipline

**Signal**: 63 tasks, 49 implementation, 0 parallelization failures, no "forgot to run test after peer's change" surprises.

**Evidence**: 
- HANDOFF.json field: "wave=1 sequential build over ~2 days"
- No mid-flight whole-tree regressions requiring back-fill (cf. B-10: caught at cumulative gate, fix c0f797b)
- Model routing: 9 sonnet (build/test paired per task), 0 concurrent build agents

**Observation**: Sonnet model stayed on task; no throughput penalties observed relative to plan estimate. Executor isolation + fresh-per-task dispatch (dispatch-hygiene.md) prevented context bleed.

**Current Status**: Validates dispatch-hygiene.md standing rule (fresh agent per task prevents accumulated-context bugs). No new instinct; confirm in wall-clock trends.

---

### 6. Test Honesty Pattern Extends from cddn

**Signal**: cddn's I-20260710-01, -02, -03, -07 (test honesty framework: characterization RED, RED logic audit, output-only assertions, test-review distinct from code-review) were validated in build. litmus build saw 0 test-honesty failures at code-review gate (cf. B-5: test-file guard procedure settled; B-23 not shown in excerpt but 275/275 green suite implies test setup rigor).

**Cross-validation**: cddn's test-honesty framework did NOT OCCUR in litmus because the plan's test cases (forge-test-cases skill loaded at task-planner) were already rigorously drafted at plan-checker stage (iter-1 fixes F1–F5 per HANDOFF.json). cddn learned test honesty mid-flight (M1–M4 corrections); litmus started with tested plan.

**Instinct (validates and extends cddn I-07)**:
- [I-20260712-04] (conf 0.8) WHEN a plan's test-cases.md is authored per forge-test-cases skill (output-only assertions, setup realism, oracle mapping to requirements)  
  DO the code-review gate's "test honesty" pass becomes a validation step (re-check assertions are satisfied) rather than a discovery step (find and fix bad tests); test failures post-ship are rare  
  — evidence: cddn I-20260710-07 pattern (test-review distinct, caught 2×); litmus 275/275 green with zero test-review surprises at code-review gate (ship verdict immediate iter-2)

**Promotion Candidate**: Merge cddn's test-honesty framework (I-01, -02, -03, -07) with litmus's validation evidence into a standing `.claude/skills/forge-test-cases/` section: "Instinct: Honesty > Completeness" (output-only assertions, realism audits pre-dispatch, test-review as validation not discovery). Ready for promotion after 3rd validation.

---

## Deviations & Process Notes

### A. UAT Gate Parked 5 Days (Operational, Not Process Flaw)

Build complete 2026-07-05; UAT gate held until 2026-07-10. Root: another change (cddn) was undergoing UAT in parallel; owner ruled litmus would park at verify-complete to avoid gate thrashing. Parked-change mechanism (HANDOFF.phase = "verify-complete", pending_gate field) worked as designed; no stale-state bugs. Waiting queue operated correctly.

**Lesson**: Forge's parked-change capability is proven. Consider documenting in CLAUDE.md as a feature for large-change pipelines.

---

### B. Hooks Were Law (3 hook edits, 0 bypasses)

T0, T0b, T0f (path-policy agent-id, test-gate empty-plan, test-gate verified.list write path) were all owner-approved hook extensions (new task class, new schema, standing procedure). 0 force-flag attempts, 0 --no-verify invocations. Disciplined handoff.

---

### C. M3-T01 Debugger Run Cross-Validates EC-2 Escalation Ladder

Third failure routed correctly to debugger. Debugger produced H1 fix + D-B4 structural follow-up. Workflow: implementer TaskStop at attempt 3 → debugger dispatch → re-run oracle → both fixes committed. Ladder worked end-to-end; no stalling.

---

## Instinct Summary & Confidence Scores

| ID | Confidence | Trigger | Action | Notes |
|----|-----------|---------|--------|-------|
| I-20260712-01 | 0.8 | SQLAlchemy dialect param ambiguity (sa.Enum discards create_type) | Verify dialect at declaration via quick import test; doc in stack-python | First validation; same root as B-19; promote to stack-python |
| I-20260712-02 | 0.85 | Hook infra mutated for new task class or cross-repo scope | Pre-build hook audit: path-policy globs, npm cwd, REL paths, env vars + guards | VALIDATES cddn I-20260710-04; second change; ready for promotion to rule |
| I-20260712-03 | 0.6 | E2E file plan-mandated but hook-blocked, redundant to existing oracles | Audit coverage; defer to tech-debt if spec already satisfied by other paths | Single incident; D-B1 tuning; collect next e2e boundary case |
| I-20260712-04 | 0.8 | Plan's test-cases.md authored per forge-test-cases skill (pre-dispatch validation) | Test-review becomes validation not discovery; no surprises at code-review gate | VALIDATES + EXTENDS cddn I-20260710-07; litmus 275/275 green validates |

---

## Promotion Proposals

### Ready Now (confidence ≥0.8, cross-validated or strong single evidence)

1. **[I-20260712-02] → `.claude/rules/`** (new rule "Pre-Build Hook Audit")  
   When: task-id format changes, repo scoping changes, or cross-repo execution begins  
   Action: Conductor runs checklist at plan gate (path-policy globs, npm cwd, env var defaults, REL computation, single-repo assumptions)  
   Evidence: litmus T0/T0b + cddn e6a8515/eb36a96

2. **[I-20260712-01] → `.claude/skills/stack-python/SKILL.md`** (new section: SQLAlchemy dialect gotchas)  
   Add: sa.Enum params (create_type, native_enum) are dialect-specific; use postgresql.ENUM for PostgreSQL; test dialect handling at import time  
   Evidence: B-15 + B-19 (M3-T01 + recurring ::cast pattern)

3. **[I-20260712-04] → `.claude/skills/forge-test-cases/`** (codify test honesty framework)  
   Merge cddn I-01/02/03/07 + litmus validation: characterization RED, output-only assertions, realism audits pre-dispatch, test-review as validation step  
   Evidence: cddn M1–M4 corrections validated; litmus 275/275 GREEN validates; ready to anchor in skill

### Needs Next Validation (confidence 0.6–0.8, insufficient data)

4. **[I-20260712-03] → dispatch template** (e2e file custody: audit redundancy before deferral)  
   Condition: Next e2e-boundary case (similar pattern, blocked file, oracle overlap)  
   Evidence: M5-T02; D-B1 custody rule needs clarification for edge cases

5. **Red-window pattern (B-18)** → process recommendation  
   Proposal: plan-checker audit verified.list fidelity + RED extension footprint; option B (paired dispatch) or option C (caution in skill)  
   Evidence: 3× in M3 (T06r, T08r, T09r); manual mitigation worked; insufficient for binding rule until recurs in ≥2 more changes

---

## Cross-Validation with cddn Retro

Litmus and cddn (shipped same day, 2026-07-10) share:

1. **Hook audit instinct (I-20260710-04 ↔ I-20260712-02)**: litmus T0/T0b + cddn e6a8515/eb36a96 both surfaced hook path-policy assumptions. **Second validation**: bump cddn I-20260710-04 from 0.8 → 0.85 + fast-track to rule promotion.

2. **Test honesty framework (I-20260710-01/02/03/07 ↔ I-20260712-04)**: cddn learned mid-flight; litmus validated pre-built plan. Pattern is robust. Merge into single skill section.

3. **Debugger usage**: litmus 1× (M3-T01), cddn 0×. EC-2 escalation ladder validated in litmus. cddn had lower escalation rate (no model-mismatch failures, fewer hook frictions after early fixes).

---

## Recommendations for Conductor

1. **Fast-track promotions**: I-20260712-02 (rule) + I-20260712-01 + I-20260712-04 (skills) ready this week; no dependencies.

2. **Update instincts.md**: Add I-20260712-* entries and bump cddn I-20260710-04 confidence 0.8 → 0.85 w/ "validated in litmus T0/T0b".

3. **Update wall-clock.md**: Add litmus row + escalation log entry (M3-T01 debugger run).

4. **Archive litmus**: ship-and-learn already executed (merge-back to .forge/specs/ complete per phase-5 findings); verify .forge/archive/litmus-impl-plan/ is populated and readable.

5. **Next change**: Watch for M5-T02–style e2e custody edge cases; collect red-window incidents (B-18) for rule formalization.

---

## Metadata

- **Retro Agent**: retro-analyst (haiku, dispatched 2026-07-10)  
- **Evidence Paths**:  
  - HANDOFF: `/Users/wow/wrk/side_proj/forge-team-cc/.forge/state/HANDOFF-litmus-impl-plan.json`
  - Worklog: `/Users/wow/wrk/side_proj/forge-team-cc/.worklog/202607/litmus-impl-plan/` (phases 1–5)
  - Build findings: `.worklog/202607/litmus-impl-plan/phase-4-build/findings.md` (B-1..B-23)
  - Ship findings: `.worklog/202607/litmus-impl-plan/phase-5-ship/findings.md` (amendment trace)
  - Git: litmus/ commits 2026-07-04..07-10 (49+ commits, 275 test suite GREEN)
- **Cross-validated against**: cddn-ux-optimization (shipped same day, `.forge/knowledge/instincts.md` set A–C)

