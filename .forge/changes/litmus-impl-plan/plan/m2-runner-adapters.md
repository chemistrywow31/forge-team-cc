# Plan m2-runner-adapters: litmus-impl-plan M2 — Runner core + 2 provider adapters + queue worker

Budget: ~14k ≤ 50% usable ctx (16k of 32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: **M2-T01** (fingerprint — each Run is stamped with its config fingerprint) from
`m2-runner-baseline.md`; and **M1 exit** (`run`/`run_result`/`task_queue` tables + `db/queue.py`
skeleton from the alembic baseline, `db/models.py`, skeleton `docker-compose.yml`). This plan is
**M2 file 2 of 3** (roadmap §3).

Requirements owned: **none** — this file is M2 infrastructure (roadmap §M2 "Runner + Adapter(2
providers)"). It has **no R-mapped registry TC** (test-cases.md covers R1–R26 only; the R-owning M2
files are baseline=R19 and receipts-approvals=R5/R6). Its RED tasks are behavioral infra guards, not
requirement oracles. It is nonetheless `skippable=false`: it is the execution engine M4's regression
Runs depend on and it produces the `run_result` set `result_set_ref` that R19's ledger traceability
consumes (roadmap "Interface handed to M3/M4").

## Coverage table (this file)

| Scope (roadmap §M2 infra) | Task | Behavioral oracle (no R-TC) | Feeds |
|---------------------------|------|-----------------------------|-------|
| Runner core (<300 lines, BC8) + Anthropic + OpenAI-compatible adapters (BC2/BC8); `run`/`run_result` produced, fingerprint-stamped | M2-T03 | mocked-provider unit + ephemeral-DB integration: run over N items → run_result rows w/ cost+latency, `run.fingerprint` = M2-T01 value | R19 `result_set_ref`; M4 regression |
| `task_queue` consumption via `FOR UPDATE SKIP LOCKED`; `runner_worker`; `docker-compose.yml` worker/queue finalization (roadmap §6) | M2-T04 | ephemeral-DB integration: concurrent claim never double-locks a row, worker drains a queued Run to `completed`; compose asserts a `worker` service | M4 async Run dispatch |

Task order (wave=1, one at a time; RED precedes its impl):
1. **M2-T03r → M2-T03** — runner core + adapters. Depends on M2-T01 (fingerprint stamp). No intra-file dep.
2. **M2-T04r → M2-T04** — queue worker + compose finalization. Depends on M2-T03 (the worker executes
   the M2-T03 runner over a claimed queue row).
Both tasks `skippable=false` (execution engine for the rest of the build). **NO live provider API call
appears in any `<verify>`** — adapters are mocked (monkeypatch) so verify stays hermetic + idempotent.

---

<task id="M2-T03r" status="pending" files="litmus/tests/unit/test_adapters.py NEW, litmus/tests/integration/test_runner.py NEW" test-first="true" budget="~2k">
  <objective>RED: failing tests proving (a) the Provider Adapter contract normalizes an Anthropic and an OpenAI-compatible response to one shape with mocked providers (no network), and (b) the runner executes a Run over N golden items, persisting one `run_result` per item with cost + latency and stamping the Run with its M2-T01 config fingerprint.</objective>
  <context>M2 infra (no owned R); BC2/BC8 (thin runner <300 lines + Provider Adapter → Anthropic / OpenAI-compatible); design.md §Affected components (`ADP` adapter) + §Data model (`run`, `run_result(run_id,item_id,verdict,reasoning,cost,latency)`). Uses M2-T01 `fingerprint()`. No registry TC — these are infra behavioral guards; do NOT add rows to `test-cases.md`.</context>
  <steps>1. `test_adapters.py` (unit, `monkeypatch` the provider SDK clients — no real network): assert an `anthropic` adapter and an `openai_compat` adapter both return the same normalized `{text, tokens_in, tokens_out, cost, latency_ms}` shape from a stubbed provider payload. 2. `test_runner.py` (integration, ephemeral Postgres rolled back per test, provider mocked): dispatch a Run over N=3 items → assert 3 `run_result` rows with per-item `cost`+`latency`, and `run.fingerprint` equals the M2-T01 fingerprint of the target config. 3. Assert a provider error on one item yields a recorded partial-failure result, not a crash. 4. Confirm all FAIL now (no runner / adapters modules).</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_adapters.py tests/integration/test_runner.py -q</verify>
  <done>Tests exist and FAIL (RED) for the right reason (modules absent, not fixture error); commit `test(runner): RED adapter contract + run→run_result (M2-T03r)`.</done>
</task>

<task id="M2-T03" status="pending" files="litmus/src/litmus/runner/runner.py NEW, litmus/src/litmus/runner/adapters/base.py NEW, litmus/src/litmus/runner/adapters/anthropic.py NEW, litmus/src/litmus/runner/adapters/openai_compat.py NEW" test-first="true" budget="~5k">
  <objective>Implement the thin runner core (<300 lines) and the Anthropic + OpenAI-compatible provider adapters so a Run executes over its items, persists fingerprint-stamped `run_result` rows with cost + latency, and records partial failures, turning M2-T03r green.</objective>
  <context>M2 infra (no owned R); BC2/BC8; design.md §Approach (runner core <300 lines behind a Provider Adapter layer) + §Data model (`run`, `run_result`). Consumes M2-T01 `fingerprint()`/`components()` to stamp each Run; writes via the M1 `run`/`run_result` models (present at M1 exit).</context>
  <steps>1. `adapters/base.py`: a `ProviderAdapter` Protocol (`complete(prompt, params) -> NormalizedResult{text,tokens_in,tokens_out,cost,latency_ms}`) + the `NormalizedResult` dataclass. 2. `adapters/anthropic.py` + `adapters/openai_compat.py`: implement the Protocol against each SDK, normalizing to `NormalizedResult`; the SDK client is injected (so tests mock it) — no import-time network. 3. `runner.py` (<300 lines): `execute_run(session, run_id)` — resolve target config, stamp `run.fingerprint` via M2-T01, iterate items through the adapter, persist one `run_result` per item (cost+latency), catch per-item provider errors into a recorded partial-failure result, update `run.status`+`cost_so_far`. 4. Run the pytest oracle (adapters mocked); keep runner.py under 300 lines. 5. `ruff check` new modules.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_adapters.py tests/integration/test_runner.py -q && uv run ruff check src/litmus/runner/runner.py src/litmus/runner/adapters/</verify>
  <done>Adapter contract + run→run_result tests pass; `run.fingerprint` stamped, per-item cost+latency persisted, partial failure recorded; runner.py <300 lines; append verify to `plan/verified.list`; commit `feat(runner): thin runner core + Anthropic/OpenAI-compat adapters (M2-T03)`.</done>
</task>

<task id="M2-T04r" status="pending" files="litmus/tests/integration/test_task_queue.py NEW, litmus/tests/unit/test_compose_worker.py NEW" test-first="true" budget="~2k">
  <objective>RED: failing tests proving (a) two concurrent consumers claiming `task_queue` via `FOR UPDATE SKIP LOCKED` never lock the same row (no double-dispatch) and the worker drains a queued Run to `completed`, and (b) `docker-compose.yml` declares a `worker` service whose command runs the runner worker.</objective>
  <context>M2 infra (no owned R); BC1 (`FOR UPDATE SKIP LOCKED` queue), BC5/BC8 (single VM + Docker Compose + Postgres queue table); design.md §Data model (`task_queue(id,run_id,status,locked_by,locked_at)`) + §Proposed source tree (`workers/runner_worker.py`, `docker-compose.yml`). Roadmap §6: compose worker/queue section finalizes in M2. No registry TC — infra guards; do NOT edit `test-cases.md`.</context>
  <steps>1. `test_task_queue.py` (integration, ephemeral Postgres): seed 2 queued rows, open two sessions each claiming with `FOR UPDATE SKIP LOCKED LIMIT 1` → assert they claim distinct rows (no overlap). 2. Same file: enqueue one Run, run the worker's drain-once step (M2-T03 runner mocked) → assert the row reaches `completed` and its `run` has `run_result` rows. 3. `test_compose_worker.py` (unit, pure `yaml.safe_load` of `docker-compose.yml` — no docker daemon): assert a `worker` service exists and its command/entrypoint references `runner_worker`, alongside `api` + `postgres` services. 4. Confirm all FAIL now (no worker; compose worker section not finalized).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_task_queue.py tests/unit/test_compose_worker.py -q</verify>
  <done>Tests exist and FAIL (RED) for the right reason (no worker / compose worker section absent); commit `test(runner): RED SKIP LOCKED queue drain + compose worker (M2-T04r)`.</done>
</task>

<task id="M2-T04" status="pending" files="litmus/src/litmus/db/queue.py, litmus/src/litmus/workers/runner_worker.py NEW, litmus/docker-compose.yml" test-first="true" budget="~5k">
  <objective>Implement `task_queue` consumption via `FOR UPDATE SKIP LOCKED`, the runner worker that drains it into the M2-T03 runner, and finalize the `docker-compose.yml` worker/queue section, turning M2-T04r green.</objective>
  <context>M2 infra (no owned R); BC1/BC5/BC8; design.md §Approach (worker process drains a Postgres queue via `SELECT … FOR UPDATE SKIP LOCKED`) + §Data model (`task_queue`) + §Proposed source tree. Roadmap §6: `docker-compose.yml` worker/queue subject completes here. Builds on the M1 `db/queue.py` skeleton + skeleton compose.</context>
  <steps>1. `db/queue.py`: `claim_next(session, worker_id)` using `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1`, set `locked_by`/`locked_at`/`status`; `mark_done`/`mark_failed` helpers (idempotent, transactional). 2. `workers/runner_worker.py`: a drain loop calling `claim_next` then M2-T03 `execute_run`, committing per row; expose a single `drain_once()` step the test drives (loop only under `__main__`). 3. `docker-compose.yml`: finalize the `worker` service (shares the api image per BC8, `command` runs `runner_worker`), depends on `postgres`, alongside `api` + `postgres:16` + the FS volume. 4. Run the pytest oracle (no docker daemon needed — compose is yaml-asserted, provider mocked); `ruff check` new/edited modules.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_task_queue.py tests/unit/test_compose_worker.py -q && uv run ruff check src/litmus/db/queue.py src/litmus/workers/runner_worker.py</verify>
  <done>SKIP LOCKED claim never double-locks, worker drains a Run to `completed`, compose declares the `worker` service; append verify to `plan/verified.list`; commit `feat(runner): SKIP LOCKED queue worker + compose worker service (M2-T04)`.</done>
</task>

---

## Notes (for the conductor / plan-checker)
- **No owned R by design**: this is M2's execution-engine infra. R5/R6 live in `m2-receipts-approvals.md`,
  R19 in `m2-runner-baseline.md`; the three M2 files together own R5, R6, R19 + DoD 1 (roadmap §M2). This
  file adds no `test-cases.md` rows (registry is R1–R26 frozen); its RED tasks are behavioral guards whose
  oracle is the mocked-provider/ephemeral-DB pytest run, satisfying EC-3 (external oracle per task).
- **M2 task range**: M2-T03, M2-T04 (this file); M2-T01/T02 in baseline, M2-T05/T06 in receipts-approvals
  — contiguous **M2-T01…M2-T06**, within the roadmap §3 `M2-T01…M2-T29` allocation.
- **Seam — `run`/`run_result`/`task_queue` tables + `db/queue.py`**: assumed present as **M1 exit**
  artifacts (roadmap M1 "alembic baseline creates all §-DDL tables", `queue.py` skeleton). If the M1 head
  lacks any of these tables/columns, M2-T03/T04 is BLOCKED on an M1 gap — escalate; do not create §-DDL
  tables here (M1 ownership).
- **Seam — third adapter**: design §Proposed source tree lists `adapters/{anthropic,openai,openai_compat}`;
  roadmap §M2 + this dispatch scope only **two** providers (Anthropic + OpenAI-compatible). A standalone
  `openai.py` is out of M2 scope; `openai_compat.py` covers OpenAI-compatible endpoints. Flagged as a
  resolvable naming seam, not a gap.
- **`docker-compose.yml` re-touched in M4**: roadmap §6 — M4 adds the event/notification env to the same
  file. M2-T04 finalizes only the worker/queue section; the M4 plan owns the notification section.
</content>
