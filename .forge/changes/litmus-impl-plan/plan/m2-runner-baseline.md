# Plan m2-runner-baseline: litmus-impl-plan M2 — fingerprint foundation + Baseline ledger

Budget: ~14k ≤ 50% usable ctx (16k of 32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: **M1 exit** (SQLAlchemy models + alembic migration head incl. `judge_config`/
`target_config`/`baseline` tables, `api/schemas/` contracts, CLI skeleton, `api/app.py`).
This plan is **M2 file 1 of 3** (see roadmap §3 multi-file provision). Siblings required to
finish M2's R-allocation + scope — see "M2 decomposition" below.

Requirements in THIS file: **R19** (Baseline append-only ledger + cross-fingerprint refusal).
Fingerprint computation (M2-T01) is the shared foundation R6 and R19 both consume; it is built
here so the sibling receipts/approvals plan (R5/R6) and runner plan can depend on it.
DoD in this file: none complete here (DoD 1 completes in the R5/R6 sibling); M2-T02 is a
prerequisite for R19's ledger-traceability leg.

Task order (wave=1, one at a time; RED precedes its impl):
1. **M2-T01r → M2-T01** — fingerprint compute + config uniqueness. No intra-file dep (foundation).
2. **M2-T02r → M2-T02** — Baseline ledger + refusal. Depends on M2-T01 (needs the fingerprint
   component breakdown to build the cross-fingerprint `component_diff`).
All tasks `skippable=false` (pipeline-blocking foundation for the rest of M2).

---

<task id="M2-T01r" status="pending" files="litmus/tests/unit/test_fingerprint.py NEW, litmus/tests/integration/test_config_fingerprint_unique.py NEW, .forge/changes/litmus-impl-plan/test-cases.md NEW" test-first="true" budget="~2k">
  <objective>RED: failing tests proving fingerprint = deterministic hash of the 7 §3 components and that judge_config/target_config reject a duplicate-component insert at the DB layer.</objective>
  <context>Supports R6/R19; source spec §3 fingerprint (`hash(prompt + model_id + model_version + params + rubric_version + dataset_version + judge_fingerprint)`); design.md §Data model (judge_config/target_config fingerprint UNIQUE). Register TC-FP-1 (determinism: same components → same hash), TC-FP-2 (any component change → different hash), TC-FP-3 (DB UNIQUE: second config with identical components → IntegrityError) in test-cases.md.</context>
  <steps>1. Create test-cases.md if absent; register TC-FP-1/2/3 mapped to the M2-T01 impl id. 2. Unit test: assert fingerprint() over the 7 named components is order-stable and changes when any one component changes. 3. Integration test: against an ephemeral Postgres 16 fixture (transactional, rolled back per test), insert a judge_config, then a second row whose components hash equal → expect IntegrityError on the UNIQUE fingerprint; repeat for target_config. 4. Confirm both tests FAIL now (no fingerprint module).</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_fingerprint.py tests/integration/test_config_fingerprint_unique.py -q</verify>
  <done>Tests exist and fail (RED) for the right reason (missing module / no compute path); TCs registered; commit `test(runner): RED fingerprint compute + config uniqueness (M2-T01r)`.</done>
</task>

<task id="M2-T01" status="pending" files="litmus/src/litmus/runner/fingerprint.py NEW, litmus/src/litmus/db/models.py, litmus/src/litmus/db/migrations/versions/m2t01_config_fingerprint.py NEW" test-first="true" budget="~5k">
  <objective>Compute the §3 configuration fingerprint and enforce judge_config/target_config fingerprint uniqueness at the DB layer, turning M2-T01r green.</objective>
  <context>R6/R19 foundation; source spec §3; design.md §Data model + BC1 (Postgres UNIQUE). Fingerprint = stable hash over prompt, model_id, model_version, params, rubric_version, dataset_version, judge_fingerprint; must expose the per-component breakdown (used by M2-T02 refusal payload). TC-FP-1/2/3.</context>
  <steps>1. Add `runner/fingerprint.py`: `fingerprint(components: Mapping) -> str` (canonical-JSON → sha256) plus `components(cfg)` returning the ordered 7-tuple mapping. 2. Wire models.py so judge_config/target_config compute+store fingerprint on insert (validator/event) and keep the UNIQUE(fingerprint) constraint from the M1 baseline; if M1 head lacks the UNIQUE index, add it in the m2t01 migration (idempotent alembic upgrade/downgrade). 3. Run the pytest oracle; DB UNIQUE violation proves the constraint, unit test proves determinism. 4. `ruff check` the new module.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_fingerprint.py tests/integration/test_config_fingerprint_unique.py -q && uv run ruff check src/litmus/runner/fingerprint.py</verify>
  <done>TC-FP-1/2/3 pass; identical-component insert raises IntegrityError; append verify to plan/verified.list; commit `feat(runner): §3 fingerprint compute + config uniqueness (M2-T01)`.</done>
</task>

<task id="M2-T02r" status="pending" files="litmus/tests/integration/test_baseline_append_only.py NEW, litmus/tests/integration/test_cross_fingerprint_refusal.py NEW, .forge/changes/litmus-impl-plan/test-cases.md" test-first="true" budget="~2k">
  <objective>RED: failing tests proving the baseline ledger rejects UPDATE/DELETE at the DB layer and that a cross-fingerprint compare is refused with a component diff + suggested action.</objective>
  <context>R19; source spec §5.4 (append-only ledger; all comparisons trace to ledger) + §8.4/§8.6 (cross-fingerprint refusal payload `{component_diff, suggested_action}`); design.md §API surface + §Data model (baseline append-only). Register TC-R19-a (UPDATE/DELETE on a baseline row → DB rejection), TC-R19-b (compare two runs with differing fingerprints → 4xx refusal naming each changed component + a suggested_action of rebuild-baseline/open-ChangeSet).</context>
  <steps>1. Register TC-R19-a/b in test-cases.md mapped to M2-T02. 2. Integration test (ephemeral Postgres, rolled back): insert a baseline row, then attempt UPDATE and DELETE → expect DB error (append-only). 3. Integration test: seed two baseline/run fingerprints differing in ≥1 component, call the compare endpoint → expect refusal payload with per-component diff and a non-empty suggested_action. 4. Confirm both FAIL now.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_baseline_append_only.py tests/integration/test_cross_fingerprint_refusal.py -q</verify>
  <done>Tests fail (RED) for the right reason (no append-only guard / no refusal path); TCs registered; commit `test(baseline): RED append-only ledger + cross-fingerprint refusal (M2-T02r)`.</done>
</task>

<task id="M2-T02" status="pending" files="litmus/src/litmus/api/routers/baseline.py NEW, litmus/src/litmus/api/schemas/baseline.py NEW, litmus/src/litmus/db/migrations/versions/m2t02_baseline_append_only.py NEW, litmus/src/litmus/api/app.py, litmus/src/litmus/cli/main.py" test-first="true" budget="~5k">
  <objective>Make the Baseline ledger append-only at the DB layer and refuse cross-fingerprint comparison with a component diff + suggested action, turning M2-T02r green (R19).</objective>
  <context>R19; source spec §5.4/§8.4/§8.6; design.md §API surface ("Cross-fingerprint compare → refusal payload `{component_diff, suggested_action}`") + §CLI map (`baseline show|verify <fingerprint>`, same payload R21). Uses M2-T01 `components()` for the diff.</context>
  <steps>1. Migration m2t02: enforce baseline append-only (BEFORE UPDATE/DELETE trigger raising, or REVOKE UPDATE,DELETE); provide a working downgrade. 2. `schemas/baseline.py`: `BaselineView` + `CrossFingerprintRefusal{component_diff, suggested_action}`. 3. `routers/baseline.py`: ledger read (`show`/`verify`) + compare endpoint that returns the refusal payload (HTTP 409/422 per §8.6) when fingerprints differ, diffing via M2-T01 `components()`. 4. Register router in app.py; wire `litmus baseline show|verify` in cli/main.py to the same endpoint (R21 single payload). 5. Run the pytest oracle; DB rejection + refusal payload prove R19. 6. `ruff check` new modules.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_baseline_append_only.py tests/integration/test_cross_fingerprint_refusal.py -q && uv run ruff check src/litmus/api/routers/baseline.py src/litmus/api/schemas/baseline.py</verify>
  <done>TC-R19-a/b pass; baseline UPDATE/DELETE DB-rejected; cross-fingerprint compare refused with component diff + suggested action; append verify to plan/verified.list; commit `feat(baseline): append-only ledger + cross-fingerprint refusal (M2-T02)`.</done>
</task>

---

## M2 decomposition (this file is 1 of 3 — siblings required, not authored here)

The full M2 scope boundary (roadmap §M2) exceeds one plan's ≤50% budget. Remaining M2 plan files
(same M2-T range, authored next; each ≤3 tasks, ≤16k):

- **m2-receipts-approvals.md** (owns **R5, R6, DoD 1**): `evidence_receipt` table + `POST
  /evidence/receipts`; `POST /approvals` guard (`version_token + receipts[] + attestation`, 422
  naming the missing item, single id, **no batch endpoint**); fingerprint-change void/dismiss path
  (R6). Depends on M2-T01 (fingerprint). DB/API oracles: 422 payload, receipt void on fingerprint
  change, endpoint enumeration proves no batch.
- **m2-runner-adapters.md** (M2 infra, no new R): `runner/runner.py` (<300 lines) +
  `runner/adapters/anthropic.py` + `runner/adapters/openai_compat.py` (Anthropic + OpenAI-compatible
  per BC2/BC8), `run`/`run_result`, `task_queue` consumption via `FOR UPDATE SKIP LOCKED`,
  `workers/runner_worker.py`, and the `docker-compose.yml` worker/queue finalization. Depends on
  M2-T01 (fingerprint stamps each Run) and feeds R19's `result_set_ref`.
