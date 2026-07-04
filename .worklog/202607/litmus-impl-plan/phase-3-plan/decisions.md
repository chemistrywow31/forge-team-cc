# Decisions — phase-3-plan (P3.0 roadmap + progress-management)

Each decision traces to findings.md (persisted by conductor) and references.md.

## D-P3-1 — Five milestones M1–M5 map 1:1 to source spec §9.5 W-bands
Adopt M1=W1–2, M2=W3–4, M3=W5–6, M4=W7–8, M5=W9–10 verbatim from source spec §9.5, each an
independently-planned band with its own task-ID range. Rationale: the source spec already sequenced
the work under its pragmatism rule; re-deriving a different decomposition would fork from the
adversarially-settled blueprint. Alternatives rejected: (a) feature-vertical slicing across weeks —
loses the spec's dependency ordering (label form 地基工序); (b) a single flat plan — violates EC-5
≤50% context budget and the ≤3-tasks/plan rule. Evidence: references — source spec §9.5;
design.md downstream-inventory item 1.

## D-P3-2 — Requirement homes assigned to the milestone of first-full-deliverability
Every R1–R26 assigned to exactly one milestone by "where the capability first becomes fully verifiable
by its own oracle", not "where a fragment first appears". Consequences that drove specific homes:
R5/R6 → M2 (evidence receipt = hash(bundle+fingerprint+…), so receipts cannot exist before the M2
fingerprint); R12 → M3 (judge-specific temperature lock, homed with judge calibration); R19 → M2
(Baseline ledger); R25/DoD6/DoD7 → M5 (a11y acceptance needs all four pages present + the §9.5 W9-10
驗收演練/AT 走查); R26 → M4 (min channel "approval arrived → inbox deep-link" is inbox-coupled, BC6
deployment precondition). Rationale: a requirement split across milestones has no single verify home
and breaks traceability. Alternative rejected: home each R where its first line of code lands — yields
un-verifiable homes (e.g. R5 in M1 before receipts exist). Evidence: references — spec-delta R5/R6/R12/
R19/R25/R26; design.md DDL (evidence_receipt, baseline); source spec §9.5 W9-10.

## D-P3-3 — Milestone-prefixed task IDs (`M{n}-T{nn}`) to prevent cross-plan collision
Five plans are authored independently (possibly by different task-planner dispatches); a flat `T{n}`
space would collide. Prefixing by milestone + non-restarting numbering across a milestone's plan files
guarantees uniqueness without central coordination. Alternative rejected: global sequential T-numbering
with a reserved-range registry — needs a shared mutable registry the plan authors would race on.
Evidence: references — forge-plan-tasks (id convention); roadmap §3.

## D-P3-4 — `verified.list` cumulative Stop-hook gate with non-interactive/root-relative/idempotent verifies
Owner-approved: implementer appends each task's `<verify>` to `litmus/plan/verified.list` in the same
atomic commit; the Stop-hook re-runs the cumulative list. This makes cross-milestone regression an
external oracle (EC-3) rather than trust. Constraint follows necessarily: because the list re-runs on
every stop, each verify MUST be non-interactive (exit code = verdict), repo-root-relative (no machine
paths / no prior-cd dependence), and idempotent (no one-shot migrate/seed). Alternative rejected:
per-task ad-hoc verification with no cumulative record — a later task silently breaking an earlier one
would pass unnoticed until UAT (EC-3 tradeoff: catching false-done early is cheaper than unwinding).
Evidence: references — CLAUDE.md hooks/State, EC-3; no external reference (local convention).

## D-P3-5 — DoD homed at capability-completion, re-drilled at M5 acceptance
Each DoD 1–7 has one home milestone (where its capability is first fully deliverable: DoD1→M2,
DoD2/3→M4, DoD4–7→M5) yet all seven are re-run in the M5 acceptance drill (§9.5 W9-10 驗收演練).
Rationale: single-home keeps the traceability matrix unambiguous while the drill preserves the source
spec's end-to-end acceptance. Alternative rejected: homing all DoD in M5 — loses early external-oracle
signal on DoD1 (M2) and DoD2/3 (M4). Evidence: references — source spec §9.6, §9.5 W9-10; uat.md
backbone U1–U7.

## D-P3-6 — Q1 scripts skeleton-in-M1 / final-at-subject-completion; Q2 synthetic example in M3
Per phase-1 rulings: M1 ships runnable skeleton dev-bootstrap.sh/Dockerfile/docker-compose.yml/Makefile
+ task specs; finals land where their subject completes (Dockerfile/compose worker → M2, dev-bootstrap
→ M3 after seed). M3 ships `seed-synthetic-standard.py` (synthetic worked-example standard) so
U18–U26 tests have a fixture; the real first standard is an owner build-time input. Alternative
rejected: polished scripts now — they depend on the not-yet-emerged `litmus/` layout (design ADR
D-20260704-10). Evidence: references — spec-delta open questions Q1/Q2; design.md ADR-lite; uat.md notes.

## D-P3-7 — M3 non-deferrable before M4; intra-M4 inbox/report concurrent-scope but wave=1 serialized
Source spec marks the label form + golden-set governance as 地基工序 不得後置, so M3 must fully precede
M4's gate tasks (a regression Run needs a calibrated judge + gold set to score against). Inbox +
Run-report skeleton are §8.3-8.4 "隨閘門並行" — concurrent *scope* with the gate, but wave=1 (local
serving) serializes actual build; ordered after the stats core so the report renders real verdicts.
Alternative rejected: deferring golden/label to M4 — contradicts the spec's non-deferral and leaves M4
regression un-scoreable. Evidence: references — source spec §9.5 W5–6/W7–8; CLAUDE.md wave=1.

## D-P3-8 — (conductor, post-review) DDL single-creator ownership, option (a) with no-orphan amendment
plan-checker iteration 1 found double-CREATE defects (findings: dim7). Adopted option (a): each table
has exactly one creating migration; M1 baseline keeps the 14 tables M1/M2 consume — including
spec_dimension/rubric/changeset, which the literal fix list would have orphaned (no other creator;
m4b consumes changeset). golden_set/golden_item→M3-T01, judge_calibration→M3-T02, annotation/batch→
M3-T04, assignment→M3-T05, event→M4-T12. Alternative rejected: option (b) M1-creates-all —
concentrates M3/M4 schema knowledge in M1 and makes later milestones ALTER-only, hostile to
incremental review. Evidence: findings — plan-checker iteration 1 fix 1; P3.7 deviation; iteration 2
ruling SOUND.

## D-P3-9 — (conductor, post-review) Canonical path root = src/litmus/... (litmus-root-relative)
plan-checker ruled the split convention a dim3 defect; canonical form follows design.md tree and
progress-management §1: files= paths relative to litmus/ (src/litmus/..., tests/..., docs/...),
verify commands prefixed cd litmus &&. All M1/M2/M4 files normalized (P3.7 F3), grep-verified zero
residuals (iteration 2). Evidence: findings — iteration 1 seam (a); iteration 2 F3.

## D-P3-10 — (conductor, recommendation for plan gate) R25 automated oracle promotion
test-cases.md marks TC-038/039 (a11y) drill-only; m5d-a11y independently planned axe-core
(axe-playwright-python) machine oracles PLUS human drills for DoD 6/7. Recommendation to owner at the
plan gate: promote TC-038/039 to e2e (axe as build-phase oracle) while keeping U6/U7 human drills as
the acceptance authority — machine catches regressions cheaply, human drill remains the DoD 6/7
verdict. Evidence: findings — P3.6 owner question; P3.5b a11y approach.
