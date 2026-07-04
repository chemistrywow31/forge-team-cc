# Roadmap: litmus-impl-plan (cross-milestone)

Scope of THIS file: the contract the five per-milestone plans conform to. It does NOT contain
milestone task lists — those are authored independently as `plan/plan-NN.md` under each milestone's
task-ID range. Source of truth: `spec-delta.md` (R1–R26, BC1–BC8), `design.md` (source tree, DDL,
API, CLI), source spec §9.5 (milestones) / §9.6 (DoD). Lane: large (milestones, each runs the
medium pipeline).

## 1. Milestones (mirror source spec §9.5 W1–2 … W9–10)

Each milestone = a 2-week deliverable band = one or more `plan-NN.md` files under its task-ID range.
Wave is ALWAYS 1 (local serving): tasks build sequentially even where scope is logically parallel.

### M1 — Domain + state machines + RACI(DB) + CLI skeleton  (W1–2)
- **Scope boundary**: `src/litmus/domain/`, `statemachine/`, `db/models.py` + alembic baseline,
  `db/queue.py` skeleton, `cli/` entrypoint skeleton (verbs wired to API stubs), `api/app.py` +
  `schemas/` contract shapes (§8.6 "W1-2 隨域模型同步補寫"). Per Q1 ruling: **skeleton**
  `scripts/dev-bootstrap.sh`, `Dockerfile`, `docker-compose.yml`, `Makefile` dev targets ship here
  as runnable skeletons + task specs (finals land in the milestone completing their subject).
- **Entry**: spec + plan gates approved; `litmus/` dir does not yet exist.
- **Exit**: alembic baseline migration creates the **M1-owned** §-DDL tables incl.
  `CHECK(approved_by <> produced_by)` (F1 DDL single-creator: `golden_set`/`golden_item`→M3-T01,
  `judge_calibration`→M3-T02, `annotation`/`batch`/`assignment`→M3-T04/T05, `event`→M4-T12 are NOT
  created by the M1 baseline — see m1-foundations.md ownership map); StandardVersion state machine
  rejects illegal transitions (R2 oracle) and same-person approval is DB-rejected (R1 oracle);
  `litmus --help` lists §8.2 verbs; `docker compose up` brings api+worker+pg.
- **Interface handed to M2**: SQLAlchemy models + migration head, the state-machine guard API, the
  `api/schemas/` request/response contracts, and the CLI→API call convention (single-payload, R21).
- **Requirements owned**: R1, R2, R21.

### M2 — Runner + Adapter(2 providers) + fingerprint + Baseline ledger  (W3–4)
- **Scope boundary**: `runner/runner.py` (<300 lines) + `runner/adapters/{anthropic,openai}.py`,
  fingerprint computation + `judge_config`/`target_config` fingerprint uniqueness, evidence-receipt
  machinery (`evidence_receipt`, `POST /evidence/receipts`), fingerprint-change void/dismiss path,
  `baseline` append-only ledger + cross-fingerprint refusal payload, `run`/`run_result`,
  `task_queue` consumption via `FOR UPDATE SKIP LOCKED`, `workers/runner_worker.py`,
  `POST /approvals` receipt+attestation guard (single id, no batch). Finalizes `docker-compose.yml`
  worker/queue section (its subject completes here).
- **Entry**: M1 exit met (models, state machine, schemas, CLI skeleton).
- **Exit**: a Run executes against 2 providers through the adapter; a fingerprint change voids
  receipts + dismisses pending approvals (R6); approve with missing receipt → 422 naming it, no batch
  endpoint exists (R5); cross-fingerprint compare refused with component diff (R19). DoD 1 (no-bypass
  approval) provable at API/CLI level here.
- **Interface handed to M3/M4**: the Runner dispatch API + Provider Adapter, the fingerprint function,
  the receipt-issuance API, and the frozen-Baseline ledger read API (comparisons trace to ledger).
- **Requirements owned**: R5, R6, R19.  **DoD owned**: DoD 1.

### M3 — Golden-set governance + Judge calibration + label form + synthetic example  (W5–6)
- **Scope boundary**: `golden/{kappa,contamination,provenance}.py`, `judge/calibration.py` + version
  pinning + temperature lock, `golden_set`/`golden_item` (provenance NOT NULL, synthetic cap),
  server-controlled blind dual annotation dispatch, **label form** (`web/` signed-capability link,
  append-only, disagreement queue) — the §8.5 地基工序, **non-deferrable, must precede M4**. Per Q2
  ruling: `scripts/seed-synthetic-standard.py` ships a **synthetic worked-example standard** here
  (the machinery + test fixture; the real first standard is an owner build-time input).
- **Entry**: M2 exit met (runner + judge invocation path + fingerprint for judge_config).
- **Exit**: κ<0.8 blocks silver→gold with blindness enforced server-side (R8); 41% synthetic rejected
  (R9); near-dup flagged by contamination (R10); uncalibrated/changed judge refuses scoring (R11);
  temp 0.5 refused (R12); AI draft cannot self-advance past `in_review`, ground_truth human-only (R7);
  label form append-only + disagreement queue (R24).
- **Interface handed to M4**: a calibrated, pinned JudgeConfig + a promoted gold set + the synthetic
  worked-example standard — the inputs a meaningful regression Run scores against.
- **Requirements owned**: R7, R8, R9, R10, R11, R12, R24.

### M4 — Regression gate + backtest + inbox + Run-report skeleton  (W7–8)  — THE HEART
- **Scope boundary**: `stats/{paired,bootstrap,resampling,ci}.py`, trigger matrix + ChangeSet state
  machine, `changeset` gate (non_negotiable terminal + general dual-sign override commit-then-reveal),
  layered smoke-before-full + cost surfacing, weekly canary, cross-model table, `web/` **approval
  inbox** (first Web write surface) + **Run-report skeleton** (verdict-first, aggregate collapsed) +
  `event` table + email deep-link + weekly digest. Per source spec: **inbox + Run-report skeletons run
  parallel to the regression gate** (concurrent scope; built sequentially under wave=1).
- **Entry**: M3 exit met (calibrated judge + gold set) AND M2 exit met (runner + baseline ledger).
- **Exit**: degraded non_negotiable → `failed`, no approve control anywhere (R3, DoD 2); general
  degrade needs Owner+Reviewer commit-then-reveal (R4); prompt diff opens ChangeSet + paired regression
  vs baseline (R13); paired-only comparison, per-slice verdict, n≈246/bootstrap/CI/K=3 (R14); canary
  flags drift → trigger (R15); smoke-first + cost visible (R16); cross-model quality/cost/latency +
  paired (R18, DoD 3); report read-only + abort CLI-only (R22); verdict-first report (R23); approval
  event → email deep-link + weekly digest (R26).
- **Interface handed to M5**: the ChangeSet gate verdict + Run-report render + the audit-writable action
  stream + the event table (M5 registers `replay ready`).
- **Requirements owned**: R3, R4, R13, R14, R15, R16, R18, R22, R23, R26.  **DoD owned**: DoD 2, DoD 3.

### M5 — Standard overview + replay report + audit tab + chain export + acceptance drill  (W9–10)
- **Scope boundary**: `replay/backtest.py` (N-day flip report, publish-gating), `audit/{hashchain,
  export}.py` (seven-element append-only SHA-256 chain + standalone-verifiable bundle), `web/` standard
  overview page + audit tab (the remaining two of the four pages), a11y acceptance across all four
  pages + label form, and the **acceptance drill** (AT/screen-reader walkthrough + receipt-ritualization
  check, source spec §10 / §9.5 W9-10). Finalizes any deployment-precondition script whose subject
  completes here.
- **Entry**: M4 exit met (gate + inbox + report + events).
- **Exit**: publish blocked until 30-day replay produced (R17, DoD 4); `litmus audit export` chain
  verifies clean then fails at a tampered link (R20, DoD 5); keyboard-only approval flow completes
  (DoD 6); screen-reader four-page + label-form walkthrough perceivable without color (R25, DoD 7).
- **Requirements owned**: R17, R20, R25.  **DoD owned**: DoD 4, DoD 5, DoD 6, DoD 7.

## 2. Dependency graph + spec-mandated orderings

```
M1 ──▶ M2 ──▶ M3 ──▶ M4 ──▶ M5
              (label form + golden-set foundation:
               NON-DEFERRABLE, must precede M4)
                       │  within M4: inbox + Run-report skeleton
                       │  are concurrent scope with the regression
                       │  gate (built sequentially — wave=1)
```
- **M1→M2**: M2 runner/receipts consume M1 models + schemas + state-machine guards.
- **M2→M4**: M4 regression compares vs the M2 frozen Baseline ledger + fingerprint.
- **M3→M4 (spec-mandated, non-deferrable)**: golden-set governance + calibrated judge are the §8.5
  地基工序 — a regression Run has nothing valid to score against until M3 lands. M4 MUST NOT start
  its gate tasks before M3 exit.
- **Intra-M4 concurrency**: inbox + Run-report skeleton are DoD 2/3 presentation and may be scoped in
  parallel plans with the gate, but wave=1 serializes execution; order them after the gate's stats
  core so the report renders real verdicts.
- **M4→M5**: replay/audit/overview build on the M4 gate verdict + event stream.

Topological build order (wave=1, one task at a time throughout): M1 → M2 → M3 → M4 → M5.

## 3. Task-ID ranges (collision-free across five independently-authored plans)

Every task ID is milestone-prefixed, so five plan authors cannot collide. Numbering per milestone
starts at T01 and increments across that milestone's `plan-NN.md` files (do NOT restart per plan file).
RED test tasks (test-engineer) take the impl id + `r` suffix and precede the impl task.

| Milestone | Task-ID prefix | Range        | Plan files (est.) |
|-----------|----------------|--------------|-------------------|
| M1        | `M1-T`         | M1-T01…M1-T29| plan-01 … plan-0k |
| M2        | `M2-T`         | M2-T01…M2-T29| plan-01 … plan-0k |
| M3        | `M3-T`         | M3-T01…M3-T39| plan-01 … plan-0k |
| M4        | `M4-T`         | M4-T01…M4-T49| plan-01 … plan-0k (heaviest — the heart) |
| M5        | `M5-T`         | M5-T01…M5-T39| plan-01 … plan-0k |

Each `plan-NN.md` still obeys forge-plan-tasks: 2–3 tasks/plan, ≤5 files/task, one verify each,
≤50% context budget. RED example: `M3-T05r` (test-engineer, from test-cases.md) precedes `M3-T05`.

## 4. Requirement coverage table (every R1–R26 → exactly one milestone)

| R | Milestone | R | Milestone | R | Milestone |
|---|-----------|---|-----------|---|-----------|
| R1  | M1 | R10 | M3 | R19 | M2 |
| R2  | M1 | R11 | M3 | R20 | M5 |
| R3  | M4 | R12 | M3 | R21 | M1 |
| R4  | M4 | R13 | M4 | R22 | M4 |
| R5  | M2 | R14 | M4 | R23 | M4 |
| R6  | M2 | R15 | M4 | R24 | M3 |
| R7  | M3 | R16 | M4 | R25 | M5 |
| R8  | M3 | R17 | M5 | R26 | M4 |
| R9  | M3 | R18 | M4 |     |    |

Totals — M1: R1,R2,R21 (3) · M2: R5,R6,R19 (3) · M3: R7,R8,R9,R10,R11,R12,R24 (7) ·
M4: R3,R4,R13,R14,R15,R16,R18,R22,R23,R26 (10) · M5: R17,R20,R25 (3). Sum = 26, each R exactly once.

## 5. DoD coverage table (every DoD 1–7 → exactly one milestone)

| DoD (§9.6) | Capability | Milestone | Verified-by R / UAT |
|-----------|------------|-----------|---------------------|
| DoD 1 | real standard draft→published, no bypass; missing receipt/attestation → 422 | M2 | R1,R5 / U2 |
| DoD 2 | deliberately degraded prompt hard-blocked on non_negotiable, no override | M4 | R3 / U1 |
| DoD 3 | model swap → quality/cost/latency table + paired conclusion | M4 | R18 / U4 |
| DoD 4 | rubric revision → 30-day historical replay report | M5 | R17 / U5 |
| DoD 5 | `litmus audit export` hash chain independently verifiable | M5 | R20 / U3 |
| DoD 6 | keyboard-only walk of full approval flow | M5 | R25 / U6 |
| DoD 7 | screen-reader four pages + label form, no color-only | M5 | R25 / U7 |

Totals — M2: DoD 1 · M4: DoD 2,3 · M5: DoD 4,5,6,7. Sum = 7, each DoD exactly once.
Note: DoD are re-run as the **M5 acceptance drill** (§9.5 W9-10); their *home* milestone is where the
underlying capability first becomes fully deliverable (table above).

## 6. Script / infra staging (Q1 ruling — skeleton in M1, finals where subject completes)

| Artifact | Skeleton | Final (subject-completion milestone) |
|----------|----------|--------------------------------------|
| `scripts/dev-bootstrap.sh` | M1 | M3 (once seed-synthetic-standard lands) |
| `Dockerfile` (api+worker share image) | M1 | M2 (worker CMD finalized with runner) |
| `docker-compose.yml` (api,worker,pg,volume) | M1 | M2 (worker/queue), M4 (event/notification env) |
| `Makefile` dev targets | M1 | incremental per milestone |
| `scripts/seed-synthetic-standard.py` | — | M3 (Q2 synthetic worked-example) |

## 7. Notes to per-milestone plan authors
- Load `forge-plan-tasks` (● verbatim task template) and `forge-test-cases` (○ for RED pairing).
- Conform to `plan/progress-management.md` for task XML schema, verify-command discipline, the
  `verified.list` convention, and the HANDOFF.json build contract.
- Every task names EXACT file paths from design.md §"Proposed source tree"; mark NEW vs modify.
- 3-strike escalation (EC-2) and wave=1 apply throughout build.
