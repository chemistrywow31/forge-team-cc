# Plan m1-cli-api: litmus-impl-plan — M1 API skeleton + CLI skeleton (R21 parity)

Budget: ~10k ≤ 50% usable ctx (16k of 32k) | Tasks: 2 impl (M1-T04, M1-T05) + 1 RED (M1-T05r) | Wave: 1
Depends on: m1-foundations (M1-T01 scaffold/pyproject, M1-T02 db models for the approval insert) | Milestone: M1 (roadmap §M1)
Requirements owned here: **R21** (CLI/API parity — one API/DB guard, no CLI defense gap).

## Requirement → task → TC coverage (this file)
| R | Task(s) | TC ids (test-engineer registers before impl; already in test-cases.md) |
|---|---------|------------------------------------------------------------------------|
| R21 | M1-T04 (API) + M1-T05 (CLI); RED M1-T05r | TC-005 (`test_guarded_action_identical_outcome_cli_and_web`) |

## Closing M1 coverage (FULL table — every roadmap §M1 allocation → exactly one m1-* task)
| M1 allocation item | Owner task | Plan file |
|--------------------|-----------|-----------|
| `src/litmus/domain/` entities | M1-T03 | m1-foundations |
| `statemachine/standard_version_sm.py` | M1-T03 | m1-foundations |
| `db/models.py` + alembic baseline (all §DDL tables, `CHECK(approved_by<>produced_by)`) | M1-T02 | m1-foundations |
| **`api/app.py` + `api/schemas/` §8.6 contract shapes** | **M1-T04** | **this** |
| **`cli/` entrypoint skeleton — §8.2 verbs; `litmus --help` lists them** | **M1-T05** | **this** |
| `db/queue.py` SKIP-LOCKED skeleton | M1-T08 | m1-scripts |
| `Dockerfile` + `docker-compose.yml` skeleton (`docker compose up` api+worker+pg) | M1-T06 | m1-scripts |
| `scripts/dev-bootstrap.sh` + `Makefile` (+ migrate/run scripts) skeleton | M1-T07 | m1-scripts |
| R1 (TC-001/002) | M1-T02 | m1-foundations |
| R2 (TC-003/004) | M1-T03 | m1-foundations |
| **R21 (TC-005)** | **M1-T04 + M1-T05** | **this** |
Result: M1 requirements R1,R2,R21 and every §M1 scope/exit item are each owned by exactly one M1 task
across m1-foundations.md + m1-cli-api.md + m1-scripts.md.

## Task order (topological, wave=1)
1. **M1-T04** API skeleton — needs M1-T02 models (the `POST /approvals` handler inserts an `approval` so the R1 CHECK is reachable). Pure contract-shape scaffold otherwise; verified by an import/OpenAPI smoke.
2. **M1-T05r → M1-T05** CLI skeleton — needs M1-T04 (CLI calls the same in-process approval guard). RED M1-T05r authors TC-005 and fails now (CLI absent); M1-T05 greens it. R21 parity proven when the identical same-person rejection is observed via both the API and the CLI.
All tasks `skippable=false` (M2 receipts/attestation guard + runner CLI verbs build directly on these).

## RED pairing note (two-component feature)
R21 parity is inherently a two-component behavior (API path AND CLI path share one guard). M1-T04 is a
`test-first="false"` API scaffold with its own structural smoke verify; the behavioral R21 oracle (TC-005)
is the single RED M1-T05r, paired with the task that completes the shared path (M1-T05). M1-T04's
approval-insert behavior is proven by that TC-005 parity oracle, mirroring how M1-T01's scaffold behavior
was proven by later tasks.

## Seams flagged (NOT fixed here)
- S1: the shared guard `record_approval` is placed in `api/routers/__init__.py` (single-sourced so CLI +
  API cannot diverge — the R21 point). M2 should extract it into a dedicated `api/services.py` layer when
  the receipt/attestation guard (R5) lands; flagged, not refactored here.
- S2: M1 `POST /approvals` enforces only the **R1** same-person CHECK. The receipt/version-token/attestation
  422 guard (R5) is M2 — so TC-005 asserts **R1-level** parity only. Do not read M1 parity as full-guard parity.
- S3: `api/schemas/` and `api/routers/` ship as consolidated single modules (`__init__.py`) in M1; M2 splits
  routers per design.md (`approvals,receipts,runs,standards,replay,baseline,audit`). That split is an M2 refactor.

<task id="M1-T04" status="pending" files="litmus/src/litmus/api/__init__.py NEW, litmus/src/litmus/api/app.py NEW, litmus/src/litmus/api/schemas/__init__.py NEW, litmus/src/litmus/api/routers/__init__.py NEW, litmus/tests/integration/test_api_smoke.py NEW" test-first="false" budget="~4k" skippable="false">
  <objective>Stand up the FastAPI app skeleton with the §8.6 contract-shape pydantic schemas and route stubs — including a single-id `POST /approvals` whose shared `record_approval` guard inserts an `approval` (R1 CHECK reachable) and NO batch-approve route — so an import/OpenAPI smoke passes; pure contract scaffold, its guard behavior proven by the M1-T05r parity oracle.</objective>
  <context>R21; design.md §"API surface (§8.6 contract shapes)" (`POST /approvals {id,version_token,receipts[],attestation}`→200|422|409, single id, no batch; `POST /evidence/receipts`; `GET /runs/{id}/progress`; list endpoints same payload CLI+Web; cross-fingerprint refusal `{component_diff,suggested_action}`) + §"Proposed source tree" (`api/app.py`, `schemas/`, `routers/`). Reuses M1-T02 models. Seams S1/S2/S3. stack-python (pydantic at boundary, mypy strict, no import-time side effects).</context>
  <steps>1. `schemas/__init__.py`: pydantic request/response models for the §8.6 shapes (ApprovalRequest, ReceiptRequest/Response, RunProgress, paginated list params, CrossFingerprintRefusal). 2. `routers/__init__.py`: an APIRouter with `POST /approvals` (single id) + stub handlers for receipts/runs-progress/list; module-level `record_approval(session, payload)` that inserts an `approval` and maps `IntegrityError` (R1 CHECK) → HTTP 422 — the single shared guard (S1). 3. Deliberately define NO `/approvals/batch` route (R5/TC-007 anchor). 4. `app.py`: `create_app()` builds FastAPI, includes the router; no import-time side effects. 5. `tests/integration/test_api_smoke.py`: assert app imports, `POST /approvals` route registered, `record_approval` importable, and OpenAPI paths contain no batch-approve route. 6. Types on all signatures.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_api_smoke.py -q && uv run ruff check src/litmus/api && uv run mypy src/litmus/api</verify>
  <done>Smoke green (app boots, single-id approvals route present, no batch route, schemas load); append this verify line to plan/verified.list; commit `feat(api): FastAPI skeleton + §8.6 contract shapes + shared approval guard (M1-T04)`.</done>
</task>

<task id="M1-T05r" status="pending" files="litmus/tests/integration/test_cli_web_parity.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>Author the failing (RED) integration test proving R21: a same-person approve (approved_by==produced_by) is rejected identically whether driven through the API (`POST /approvals` via TestClient) or through the CLI (`litmus std approve`), because both route through the one shared `record_approval` guard.</objective>
  <context>R21; design.md §"CLI command map (§8.2)" (`std approve --receipt --fingerprint`) + §"API surface" (single-payload `POST /approvals`); TC-005 (`tests/integration/test_cli_web_parity.py::test_guarded_action_identical_outcome_cli_and_web`, already registered in test-cases.md — reference only). Uses the M1-T01 testcontainers PG fixture + alembic head. Assigned: test-engineer.</context>
  <steps>1. Spin the T01 PG fixture; `alembic upgrade head`. 2. Build a same-person approval payload (approved_by==produced_by). 3. API path: submit via FastAPI TestClient `POST /approvals` → expect 422 (R1 CHECK surfaced). 4. CLI path: invoke the `litmus std approve` entrypoint (in-process runner) with the same payload → expect the identical rejection (non-zero exit / same error mapping). 5. Assert both outcomes match (same guard, no CLI defense gap). 6. Confirm the test FAILS now (CLI entrypoint absent; API half may already pass — overall red).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_cli_web_parity.py -q</verify>
  <done>Command exits non-zero (RED — CLI path absent) for the documented reason; do NOT append to verified.list; M1-T05 greens and appends. Commit `test(cli): RED CLI/Web guard-parity (M1-T05r)`.</done>
</task>

<task id="M1-T05" status="pending" files="litmus/src/litmus/cli/__init__.py NEW, litmus/src/litmus/cli/main.py NEW, litmus/pyproject.toml" test-first="true" budget="~4k" skippable="false">
  <objective>Implement the `litmus` CLI skeleton mapping the §8.2 verbs and routing `std approve` through the same in-process `record_approval` guard as the API, so TC-005 greens (same-person approve rejected identically via CLI and API) and `litmus --help` lists the §8.2 verbs.</objective>
  <context>R21; design.md §"CLI command map (§8.2)" (`std new|submit|publish`, `std approve --receipt --fingerprint`, `dataset label|kappa|promote`, `judge calibrate`, `run --target`, `run abort <id>`, `change open|status|show`, `replay --window`, `baseline show|verify`, `audit export`) + §"Proposed source tree" (`cli/` entrypoint → same API). Reuses M1-T04 `record_approval` (S1 single guard). TC-005. Greens M1-T05r. stack-python (`__main__` entry only in cli; mypy strict).</context>
  <steps>1. `cli/main.py`: argparse/typer entrypoint registering the §8.2 verb tree (subcommands may be stubs, but ALL verbs present so `--help` lists them). 2. Wire `std approve` to call the shared `record_approval` guard (import from `api.routers`) against a session — identical path to the API (S1). 3. Map a guard rejection to a non-zero exit + message matching the API's. 4. `cli/__init__.py`: export the entry callable. 5. `pyproject.toml`: add `[project.scripts] litmus = "litmus.cli.main:main"`. 6. Run M1-T05r to GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_cli_web_parity.py -q && uv run ruff check src/litmus/cli && uv run mypy src/litmus/cli</verify>
  <done>TC-005 passes (identical same-person rejection via CLI + API); `litmus --help` lists §8.2 verbs; append this verify line to plan/verified.list; commit `feat(cli): litmus §8.2 verb skeleton + shared approve guard (M1-T05)`.</done>
</task>
</content>
