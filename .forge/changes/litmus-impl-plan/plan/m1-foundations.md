# Plan m1-foundations: litmus-impl-plan — M1 enforcement-core foundations (scaffold + DB + state machine)

Budget: ~15.5k ≤ 50% usable ctx (16k of 32k) | Tasks: 3 impl (M1-T01–M1-T03) + 2 RED pairs | Wave: 1
Depends on: none (M1 entry — `litmus/` dir does not yet exist) | Milestone: M1 (roadmap §M1)
Requirements owned here: **R1** (DB duty-separation), **R2** (StandardVersion lifecycle).
Deferred to M1 follow-up plans (NOT this file): **R21** (CLI/API parity), `db/queue.py` skeleton,
`api/app.py` + `api/schemas/`, `cli/` skeleton, and the Q1 script/infra skeletons
(`dev-bootstrap.sh`, `Dockerfile`, `docker-compose.yml`, `Makefile`). See findings note — the
≤16k-sum + 2–3-task hard caps make full M1 impossible in one file; roadmap §3 mandates plan-01…plan-0k.

## DDL table ownership map (F1 single-creator — each §DDL table has EXACTLY one creator)
The M1 baseline migration (M1-T02, `0001_baseline.py`) creates ONLY the M1-owned tables — the tables
M1/M2 consume plus the standard-definition + changeset tables whose only creator is M1:
**standard, standard_version, spec_dimension, rubric, judge_config, target_config, run, run_result,
baseline, changeset, approval (+ `CHECK(approved_by <> produced_by)`), evidence_receipt, audit_record,
task_queue** (14 tables). It does NOT create the tables owned downstream:
- `golden_set`, `golden_item` → created by **M3-T01** (`m3a_golden_set.py`).
- `judge_calibration` → created by **M3-T02** (`m3b_judge_calibration.py`).
- `annotation`, `batch`, `assignment` → created by **M3-T04/T05** label-form migrations.
- `event` → created by **M4-T12** (`m4_event.py`).
M1-T02r asserts only the M1-owned tables exist and MUST NOT assert the downstream-owned tables.

## Requirement → task → TC coverage (this file)
| R | Task(s) | TC ids (test-engineer registers in test-cases.md before impl) |
|---|---------|----------------------------------------------------------------|
| R1 | M1-T02 (RED M1-T02r) | TC-R1-a (approved_by=produced_by rejected), TC-R1-b (1-person → separation_of_duties:false) |
| R2 | M1-T03 (RED M1-T03r) | TC-R2-a (illegal skip rejected), TC-R2-b (κ<0.8 blocks calibrating→baselined) |

## Task order (topological, wave=1)
1. **M1-T01** scaffold — no dep; every later task imports the package + tooling it lays down.
2. **M1-T02r → M1-T02** DB models+migration (R1) — needs T01 (pyproject deps, src-layout).
3. **M1-T03r → M1-T03** StandardVersion state machine (R2) — needs T01; domain-only, independent of T02.
All tasks `skippable=false` (foundation; every downstream milestone consumes them).

<task id="M1-T01" status="pending" files="pyproject.toml NEW, src/litmus/__init__.py NEW, src/litmus/config.py NEW, tests/conftest.py NEW, tests/test_smoke.py NEW" test-first="false" budget="~2.5k" skippable="false">
  <objective>Stand up the `litmus/` uv project (BC2/BC7 toolchain) so a smoke import + config load pass under ruff+mypy — pure scaffold, no behavioral R scenario.</objective>
  <context>BC1,BC2,BC7,BC8; design.md §"Proposed source tree" (pyproject line); stack-python (uv/ruff/mypy-strict/src-layout). No RED pair — scaffold has no oracle scenario.</context>
  <steps>1. `uv init` src-layout under `litmus/`; pin Python 3.12. 2. Add deps: fastapi, pydantic, sqlalchemy, alembic, psycopg[binary], pytest, testcontainers[postgres]; dev: ruff, mypy. 3. pyproject: ruff config + `[tool.mypy] strict=true` on `src/litmus`. 4. `config.py`: pydantic Settings loading DB URL from env (no import-time side effects). 5. `tests/conftest.py`: ephemeral-Postgres fixture (testcontainers, session-scoped, torn down) for later integration tests. 6. `tests/test_smoke.py`: assert `import litmus` + `config.Settings()` loads.</steps>
  <verify>cd litmus && uv sync && uv run pytest tests/test_smoke.py -q && uv run ruff check src && uv run mypy src/litmus</verify>
  <done>Smoke test + lint + mypy green; append verify line to plan/verified.list; commit `chore(scaffold): litmus uv project + tooling (M1-T01)`.</done>
</task>

<task id="M1-T02r" status="pending" files="tests/integration/test_db_constraints.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>Author failing (RED) integration tests proving R1: same-person approval is DB-rejected and a 1-person deployment tags audit records `separation_of_duties:false`, plus that the baseline migration creates every M1-owned table (and NOT the downstream-owned tables).</objective>
  <context>R1; design.md §"Data model — DDL sketch" (approval CHECK, audit_record); spec-delta R1 scenarios; the DDL ownership map above (M1-owned = 14 tables; golden_set/golden_item/judge_calibration/annotation/batch/assignment/event owned downstream); register TC-R1-a, TC-R1-b in test-cases.md. Assigned: test-engineer.</context>
  <steps>1. Use the T01 testcontainers PG fixture; run alembic upgrade head in-fixture. 2. Test A: insert `approval` with approved_by==produced_by → expect IntegrityError (CHECK). 3. Test B: introspect and assert every M1-owned table exists (the 14 in the ownership map) AND assert golden_set/golden_item/judge_calibration/event are NOT created by the baseline (they are downstream-owned). 4. Test C: recording an approval under a 1-person org yields audit_record.separation_of_duties==false and sampling_audit=='none'. 5. Confirm all three FAIL now (no models/migration yet).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_db_constraints.py -q</verify>
  <done>Command exits non-zero (RED, tables/models absent) for the documented reason — do NOT append to verified.list; M1-T02 greens and appends. Commit `test(db): RED duty-separation + schema constraints (M1-T02r)`.</done>
</task>

<task id="M1-T02" status="pending" files="src/litmus/db/__init__.py NEW, src/litmus/db/models.py NEW, alembic.ini NEW, src/litmus/db/migrations/env.py NEW, src/litmus/db/migrations/versions/0001_baseline.py NEW" test-first="true" budget="~5k" skippable="false">
  <objective>Define the M1-owned SQLAlchemy models and an alembic baseline migration so the R1 RED tests green: `CHECK(approved_by <> produced_by)` rejects same-person approval and every M1-owned table (and no downstream-owned table) is created.</objective>
  <context>R1; design.md §"Data model — DDL sketch"; DDL ownership map above. M1-owned tables created here: standard, standard_version, spec_dimension, rubric, judge_config, target_config, run, run_result, baseline, changeset, approval, evidence_receipt, audit_record, task_queue. NOT created here (downstream-owned, single-creator): golden_set, golden_item (M3-T01), judge_calibration (M3-T02), annotation/batch/assignment (M3-T04/T05), event (M4-T12). BC1 (PG16); TC-R1-a/b. Greens M1-T02r.</context>
  <steps>1. `models.py`: declarative models for every M1-owned table; provenance/state as Enum columns; JSONB bodies. 2. `approval`: table `CheckConstraint('approved_by <> produced_by')`; `audit_record`: separation_of_duties + sampling_audit columns. 3. Wire alembic (`alembic.ini`, `migrations/env.py` targeting models metadata). 4. Author `0001_baseline.py` creating exactly the 14 M1-owned tables + the CHECK — do NOT create golden_set/golden_item/judge_calibration/event (downstream migrations own those); review autogen, do not hand-skip a M1-owned table. 5. Run M1-T02r to GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_db_constraints.py -q && uv run ruff check src/litmus/db</verify>
  <done>R1 scenarios pass (CHECK rejects same-person approval; all M1-owned tables present, downstream tables absent; 1-person → separation_of_duties:false); append verify to plan/verified.list; commit `feat(db): baseline schema + duty-separation constraint (M1-T02)`.</done>
</task>

<task id="M1-T03r" status="pending" files="tests/unit/statemachine/test_standard_version_sm.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>Author failing (RED) unit tests proving R2: the StandardVersion state machine allows only §4.1 transitions, rejects skips (approved_direction→published), and computes guards from system inputs (κ, judge P/R, n) — never a human-asserted flag.</objective>
  <context>R2; source spec §4.1 graph (draft→in_review→approved_direction→calibrating→baselined→published→superseded|retired, plus in_review→draft, calibrating→approved_direction); spec-delta R2 scenarios; register TC-R2-a, TC-R2-b. Assigned: test-engineer.</context>
  <steps>1. Parametrize the full legal-transition set → allowed. 2. Test skip approved_direction→published → IllegalTransition raised, state unchanged. 3. Test calibrating→baselined with κ=0.7 → guard fails (κ<0.8), stays calibrating. 4. Test the guard reads a supplied κ/P-R/n, not a caller-passed "ok" boolean. 5. Confirm all FAIL now (no state machine yet).</steps>
  <verify>cd litmus && uv run pytest tests/unit/statemachine/test_standard_version_sm.py -q</verify>
  <done>Command exits non-zero (RED) — do NOT append to verified.list; M1-T03 greens and appends. Commit `test(statemachine): RED StandardVersion lifecycle guards (M1-T03r)`.</done>
</task>

<task id="M1-T03" status="pending" files="src/litmus/domain/__init__.py NEW, src/litmus/statemachine/__init__.py NEW, src/litmus/statemachine/standard_version_sm.py NEW" test-first="true" budget="~4k" skippable="false">
  <objective>Implement the pure-domain StandardVersion state machine (§4.1) whose guards are computed from system inputs, greening the R2 RED tests: illegal transitions raise and κ<0.8 blocks calibrating→baselined.</objective>
  <context>R2; source spec §4.1; design.md §"Proposed source tree" (statemachine/standard_version_sm.py, domain/); TC-R2-a/b. No DB dependency (skip is impossible by construction). Greens M1-T03r.</context>
  <steps>1. `domain/__init__.py`: StandardVersion state Enum + minimal entity. 2. `standard_version_sm.py`: encode the §4.1 transition table as data. 3. `transition(state, event, guards)` raises `IllegalTransition` on any edge not in the table. 4. Guard functions take computed κ / judge P-R / sample-n values and gate calibrating→baselined (κ≥0.8 etc.); reject a bare human "approved" flag. 5. Types on all signatures (mypy strict). 6. Run M1-T03r to GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/unit/statemachine/test_standard_version_sm.py -q && uv run ruff check src/litmus/statemachine src/litmus/domain && uv run mypy src/litmus/statemachine</verify>
  <done>R2 scenarios pass (skip rejected; κ<0.8 blocks promotion); append verify to plan/verified.list; commit `feat(statemachine): StandardVersion lifecycle guards (M1-T03)`.</done>
</task>
