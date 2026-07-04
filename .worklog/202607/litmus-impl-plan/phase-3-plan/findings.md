# Findings — litmus-impl-plan / phase-3-plan

(P3.0 authored by task-planner dispatch aa57e4de; persisted by conductor per dispatch-hygiene
rule. P3.1–P3.6 findings appended below as their dispatches return. Content verbatim.)

## P3.0 — roadmap + progress-management (task-planner, DONE_WITH_CONCERNS)

F1 — Five milestones map 1:1 to source spec §9.5 W-bands; no re-decomposition needed. M4 (regression gate, W7–8) is "the heart" and carries 10 R's — it will need the most plan files (3–4); M1/M2/M5 carry 3 R's each, M3 carries 7. Traces: references source spec §9.5; spec-delta Group headers (D header = "the heart").

F2 — Requirement allocation is total and disjoint: all R1–R26 homed to exactly one milestone (M1:3, M2:3, M3:7, M4:10, M5:3 = 26). Key non-obvious homes forced by dependency: R5/R6→M2 (receipt = hash including fingerprint, which is an M2 artifact, so receipts cannot predate M2); R25/DoD6/DoD7→M5 (a11y acceptance needs all four pages + the W9-10 AT 走查). Traces: spec-delta R5/R6 scenarios; design DDL evidence_receipt; source spec §9.5 W9-10.

F3 — DoD 1–7 each homed at capability-completion (DoD1→M2, DoD2/3→M4, DoD4–7→M5) and re-drilled at the M5 acceptance drill. Backbone U1–U7 = DoD 1–7 give each an external-oracle UAT. Traces: uat.md backbone; source spec §9.6.

F4 — Collision risk across five independently-authored plans resolved by milestone-prefixed non-restarting task IDs (`M{n}-T{nn}`, RED = `…r`). No shared registry needed. Traces: forge-plan-tasks id rules.

F5 — `verified.list` convention converts cross-milestone regression into an external oracle (EC-3): same-commit append + cumulative Stop-hook re-run. This forces three verify-command properties (non-interactive, repo-root-relative, idempotent) — a plan-checker reject criterion. No external reference exists; local owner-approved convention. Traces: CLAUDE.md hooks/State; EC-3.

F6 — Spec-mandated ordering captured: M3 golden-set/label-form is 地基工序 不得後置 → must fully precede M4; intra-M4 inbox+Run-report are 隨閘門並行 (concurrent scope) but wave=1 serializes build. Traces: source spec §9.5 W5–6/W7–8; CLAUDE.md wave=1.

F7 — Q1 (scripts skeleton in M1, final at subject-completion) and Q2 (synthetic worked-example standard in M3) staged in roadmap §6; these remain open questions pending the spec HUMAN GATE — if the owner revises either, roadmap §6 and M3's seed task change.

**Conductor resolution of the P3.0 concern (2026-07-04)**: the concern in F7/STATUS is stale —
the spec HUMAN GATE was approved by the owner (/gate approve, HANDOFF gate_log) WITH the Q1/Q2
defaults explicitly listed in the gate announcement. Q1/Q2 are settled; milestone planning may
proceed. The DONE_WITH_CONCERNS status is preserved here, not summarized away (EC-1).

## P3.1–P3.6 round-1 findings (six parallel dispatches, all DONE_WITH_CONCERNS — verbatim summaries)

### Shared concern (P3.1/P3.2/P3.3/P3.5, resolved by conductor)
Dispatch said "single plan file per milestone"; forge-plan-tasks caps each plan at ≤50% context
budget / 2–3 impl tasks. Planners correctly let the budget rule win (EC-4, EC-5), authored the
first file(s), and enumerated sibling files in-plan. Conductor accepts: round-2 dispatches
(P3.1b/2b/3b/5b, fresh agents) author the siblings. NOT a plan defect.

### P3.1 m1-foundations (a8e51142): R1→M1-T02, R2→M1-T03; scaffold M1-T01. RED tasks never append
to verified.list (impl verifies only). R1 oracle via ephemeral Postgres 16 fixture (PG-only
constraints, BC1). Siblings needed: m1-cli-api (R21), m1-scripts (Q1 skeletons).
### P3.2 m2-runner-baseline (a246e139): fingerprint+R19 done. Siblings: m2-receipts-approvals
(R5,R6,DoD1), m2-runner-adapters. SEAM FLAG: M1 migration owns judge/target/baseline tables vs
M2 "append-only baseline" — M2 adds compute/store path, UNIQUE/trigger only if M1 head lacks it.
### P3.3 m3-goldenset-judge (a2fb0d48): R9,R11,R12,R7(ground-truth arm). R7 split across files
(SM arm deferred) — plan-checker must trace milestone-wide. Siblings: m3-contamination (R10),
m3-kappa-promote (R8), m3-standard-sm (R7 arm), m3-labelform ×2 (R24), m3-seed-synthetic (Q2).
### P3.4 m4a–m4f (a0a95912): COMPLETE — 10 R's + DoD2/3, M4-T01..T12. Deviations flagged: replay
(R17) NOT in M4 (roadmap homes it M5; check vs source spec §9.5 W7-8 replay engine wording);
6 files > "up to four" (budget wins). Ambiguity resolved: event table via new M4 migration.
New api/ paths beyond design tree enumerated — plan-checker confirm vs design.md.
### P3.5 m5 file 1 (a992a362): audit-chain core R20/DoD5 done. Siblings plan-02..06: R17, R25,
DoD4/6/7, three pages, acceptance drill, docs. Script finals NOT in M5 (roadmap §6 homes them
M2/M3/M4); only BC6 email precondition + acceptance-env smoke complete in M5.
### P3.6 test-cases.md (af7c99d4): 65 cases (39 automated, 26 drills), all R1–R26 covered, zero
gaps claimed. OWNER QUESTION for plan gate: R25 a11y — accept automated axe/playwright scan as
build-phase oracle (promotes TC-038/039 e2e) or keep drill-only?

## P3.1b/2b/3b/5b round-2 findings (four parallel fresh dispatches)

### P3.1b M1 siblings (af19c13e, DONE_WITH_CONCERNS): m1-cli-api (M1-T04/05, R21), m1-scripts
(M1-T06..08, no R). Coverage closed. Seams S1–S5 flagged, notably S4: M1-T06 verify needs docker
CLI on the Stop-hook host — down-scope to YAML lint if absent.
### P3.2b M2 siblings (a5aa9dc7, DONE): m2-runner-adapters (T03/04, infra no-R), m2-receipts-
approvals (T05/06 = R5+DoD1, R6). Batch-approve route-absence structural test (TC-007). Seams:
M1 must supply receipt/run/queue tables else M2 BLOCKED (not patched); approval.status column vs
M1 head; third adapter out of scope; compose re-touched in M4.
### P3.3b M3 siblings (a42ead12, DONE): six files, M3-T03..T10, full R7/R8/R10/R24+Q2 closure;
R7 both arms traced (T01 ground-truth, T06 SM). Blind guarantee enforced server-side at schema
level (T05) + HTTP boundary (T07). Three new DB migrations (annotation/batch/assignment).
### P3.5b M5 siblings (af671e87, DONE_WITH_CONCERNS): five files, M5-T03..T13; R17/R20-tab/R25/
BC6/docs covered. PATH-CONVENTION INCONSISTENCY flagged: m5* uses src/litmus/... while some m4*
use litmus/src/... — plan-checker must force one convention. plan-01 (m5-reports) RED-into-
verified.list wording contradicts convention — reconcile. New build deps: axe-playwright-python,
pymarkdown. a11y: axe machine oracle + human drills (answers P3.6's R25 question in practice —
recommend promoting TC-038/039 to e2e at the plan gate).

## plan-checker iteration 1 (a02b3a30, fresh dispatch) — VERDICT: REJECT

Dimensions: 1 FAIL, 2 PASS, 3 FAIL, 4 PASS, 5 PASS, 6 PASS, 7 FAIL, 8 FAIL (evidence lines in
the verdict, key loci: m1-foundations M1-T02/T02r; m3-goldenset-judge + m4f dup CREATE; m4a–f +
plan-01 RED-append; m1-scripts M1-T06 docker verify).
Five required fixes: (1) single-creator DDL ownership per table; (2) strip RED-append from all
M4 REDs + plan-01 M5-T01r/T02r; (3) normalize files= root to src/litmus/... in ALL M1/M2/M4
tasks; (4) M1-T06 verify → docker-free YAML structural check; (5) refresh plan-01's stale M5
decomposition map to authored ranges.
Seam rulings: path canonical = src/litmus/ (a); RED-append defect wider than flagged (b); M1
correctly supplies M2's tables, approval.status additive OK, but M1 over-creates M3/M4 tables
(c); api/services elaboration acceptable (d); R17-in-M5 DEFENSIBLE per design deliverable
inventory (e); M1-T06 down-scope (f); ≥15 verifies sampled, all conformant except the two named
defects (g); coverage clean — no orphan, no double-owned (h).
Checkpoint commit before fixes: 5f0cb81.

## P3.7 fix application (a5ce6fb3, fresh dispatch, DONE_WITH_CONCERNS)

14 plan files edited: F1 DDL single-creator (m1-foundations T02/T02r + ownership map, m4f event
note, roadmap M1 exit line, m1-cli-api wording) — DEVIATION: only the 4 genuinely-duplicated
tables (golden_set/golden_item→M3-T01, judge_calibration→M3-T02, event→M4-T12) left M1;
spec_dimension/rubric/changeset STAY in M1 because no other migration creates them (m4b consumes
changeset) — removing them would orphan, not de-duplicate; M1 owns 14 §DDL tables. F2: 14 RED
done-lines stripped of verified.list append (12 M4 + 2 plan-01). F3: 12 files path-normalized to
src/litmus/..., verify keeps cd litmus &&. F4: M1-T06 → pytest yaml.safe_load structural check,
S4 resolved. F5: plan-01 M5 map refreshed to authored ranges. Nothing committed by agent;
conductor commit follows. F1 deviation flagged for plan-checker iteration 2.

## plan-checker iteration 2 (ab527a9c, fresh dispatch) — VERDICT: APPROVED, 8/8 PASS

All five fixes grep-verified with evidence lines: single-creator DDL holds across all 10
migrations (M1=14 tables incl. spec_dimension/rubric/changeset — deviation ruled SOUND, no other
creator exists; golden_set/golden_item→M3-T01, judge_calibration→M3-T02, annotation/batch→M3-T04,
assignment→M3-T05, event→M4-T12); all 41 RED done-lines exclude verified.list; zero litmus/-
prefixed paths remain; M1-T06 oracle docker-free; plan-01 map exact. Regression: dim4 no R
orphaned; dim5 M2/M4 consume only M1-owned tables, no forward refs. Checker's own caveat
(EC-3): this is a model-judged verdict — binding oracles remain the human plan gate + build
tests. Final plan stats: 28 files in plan/, 49 impl tasks + 41 RED pairs, M1–M5.
