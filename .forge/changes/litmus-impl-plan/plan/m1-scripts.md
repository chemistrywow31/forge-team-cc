# Plan m1-scripts: litmus-impl-plan — M1 Q1 script/infra skeletons + db/queue.py skeleton

Budget: ~8k ≤ 50% usable ctx (16k of 32k) | Tasks: 3 impl (M1-T06, M1-T07, M1-T08) + 0 RED | Wave: 1
Depends on: m1-foundations (M1-T01 scaffold/pyproject, M1-T02 alembic head + task_queue model) | Milestone: M1 (roadmap §M1, §6)
Requirements owned here: **none** — these are the roadmap §6 Q1 skeletons + the `db/queue.py` skeleton
(non-R structural scope items). Per roadmap §6, finals land in the milestone completing each subject
(Dockerfile/compose→M2, dev-bootstrap→M3). `scripts/seed-synthetic-standard.py` is intentionally NOT
in M1 (roadmap §6: no M1 skeleton, ships M3 under Q2).

## Requirement → task → TC coverage (this file)
| R | Task(s) | TC ids |
|---|---------|--------|
| (none — skeletons) | M1-T06, M1-T07, M1-T08 | none (no behavioral R scenario; see §"No-RED justification") |

## No-RED justification
All three tasks are `test-first="false"` pure skeletons with a runnable structural verify — the same
scaffold exception M1-T01 used ("No RED pair — scaffold has no oracle scenario"). Their runtime behavior
(queue consumption via SKIP LOCKED, `docker compose up`) is exercised by M2 R-tasks, not here.

## Closing M1 coverage (this file's slice — the FULL cross-file table lives in m1-cli-api.md header)
| M1 allocation item (roadmap §M1 / §6) | Owner task |
|---------------------------------------|-----------|
| `Dockerfile` + `docker-compose.yml` skeleton; exit "`docker compose up` api+worker+pg" | **M1-T06** |
| `scripts/dev-bootstrap.sh` + `migrate.sh` + `run-api.sh` + `run-worker.sh` + `Makefile` skeleton | **M1-T07** |
| `db/queue.py` `FOR UPDATE SKIP LOCKED` skeleton | **M1-T08** |
With m1-foundations.md (M1-T01..T03) and m1-cli-api.md (M1-T04..T05), every roadmap §M1 item is owned once.

## Task order (topological, wave=1)
1. **M1-T06** container skeletons — no code dep; declares the api+worker+pg topology M1-T07 scripts drive.
2. **M1-T07** dev scripts + Makefile — references the M1-T06 compose services + M1-T02 alembic head.
3. **M1-T08** `db/queue.py` skeleton — needs M1-T01 package layout + M1-T02 task_queue model; independent of T06/T07.
All tasks `skippable=false` (M2 finalizes compose/worker + consumes the queue skeleton).

## Seams flagged (NOT fixed here)
- S4 (RESOLVED by F4): the M1-T06 verify no longer shells out to the docker CLI (`docker compose config`
  required docker on the Stop-hook host). It is now a docker-free `yaml.safe_load` structural pytest
  (mirroring M2-T04r's `test_compose_worker.py`) — deterministic, non-interactive, idempotent, no daemon.
- S5: worker CMD in the Dockerfile and the worker/queue section of compose are M1 **skeletons**; M2
  finalizes them with the runner (roadmap §6). Do not treat the skeleton CMD as final.

<task id="M1-T06" status="pending" files="Dockerfile NEW, docker-compose.yml NEW, .dockerignore NEW, tests/unit/test_compose_skeleton.py NEW" test-first="false" budget="~2.5k" skippable="false">
  <objective>Ship runnable Docker skeletons — a multi-stage image the api and worker share (differ by CMD) and a compose file bringing up api + worker + postgres:16 with a data volume — so a docker-free `yaml.safe_load` structural pytest asserts the api+worker+pg topology (skeleton; finals land M2).</objective>
  <context>roadmap §M1 (exit: `docker compose up` brings api+worker+pg) + §6 (Q1 skeleton in M1, final M2); design.md §Approach (FastAPI api + separate worker, same codebase; PostgreSQL 16 single store) + §"Proposed source tree" (Dockerfile "api+worker share image, differ by CMD"; compose "api, worker, postgres:16, volume"). BC1 (PG16). Pure skeleton — no RED (S5). Verify is docker-CLI-free per F4 / S4 (structural yaml test, mirrors M2-T04r's `test_compose_worker.py`).</context>
  <steps>1. `Dockerfile`: multi-stage (uv sync build stage → slim runtime), default CMD launches the api; document the worker override CMD in a comment (finalized M2). 2. `.dockerignore`: exclude `.venv`, `__pycache__`, test artifacts. 3. `docker-compose.yml`: services `api` (build ., ports, env DB URL), `worker` (same image, worker CMD), `postgres` (image `postgres:16`, healthcheck, named volume), `pg_data` volume; api+worker `depends_on` postgres. 4. Keep values env-driven (no secrets in file). 5. `tests/unit/test_compose_skeleton.py` (pure `yaml.safe_load` of `docker-compose.yml` — no docker daemon): assert `api`, `worker`, `postgres` services exist, `postgres` uses image `postgres:16`, a named volume is declared, and api/worker `depends_on` postgres.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_compose_skeleton.py -q</verify>
  <done>Structural yaml test asserts the api+worker+pg topology (no docker daemon needed); append this verify line to plan/verified.list; commit `chore(infra): api+worker+pg docker skeletons (M1-T06)`.</done>
</task>

<task id="M1-T07" status="pending" files="scripts/dev-bootstrap.sh NEW, scripts/migrate.sh NEW, scripts/run-api.sh NEW, scripts/run-worker.sh NEW, Makefile NEW" test-first="false" budget="~3k" skippable="false">
  <objective>Ship runnable dev-workflow skeletons — bootstrap, migrate, run-api, run-worker shell scripts plus a Makefile wiring the §"Proposed source tree" dev targets — so every script passes `bash -n` and `make -n` dry-runs the targets (skeleton; dev-bootstrap final lands M3 with the synthetic seed).</objective>
  <context>roadmap §M1 + §6 (dev-bootstrap/Makefile Q1 skeleton in M1; dev-bootstrap final M3); design.md §"Proposed source tree" (scripts/: dev-bootstrap.sh, migrate.sh, run-api.sh, run-worker.sh; Makefile targets bootstrap, migrate, seed, run-api, run-worker, test). Reuses M1-T02 alembic head. `seed-synthetic-standard.py` intentionally excluded (roadmap §6). Pure skeleton — no RED.</context>
  <steps>1. `migrate.sh`: `uv run alembic upgrade head` (idempotent). 2. `run-api.sh` / `run-worker.sh`: launch the api / worker (uvicorn / worker entry), env-driven. 3. `dev-bootstrap.sh`: `uv sync` → create db → call `migrate.sh` → placeholder TODO for the M3 synthetic seed (commented, roadmap §6). 4. All scripts start `#!/usr/bin/env bash` + `set -euo pipefail`. 5. `Makefile`: `.PHONY` targets bootstrap|migrate|seed|run-api|run-worker|test mapping to the scripts / `uv run pytest`. 6. Ensure `bash -n` clean on each script and `make -n test` resolves.</steps>
  <verify>cd litmus && bash -n scripts/dev-bootstrap.sh && bash -n scripts/migrate.sh && bash -n scripts/run-api.sh && bash -n scripts/run-worker.sh && make -n test</verify>
  <done>All scripts syntax-clean and Make targets dry-run resolve; append this verify line to plan/verified.list; commit `chore(scripts): dev-bootstrap + migrate/run + Makefile skeletons (M1-T07)`.</done>
</task>

<task id="M1-T08" status="pending" files="src/litmus/db/queue.py NEW, tests/unit/db/test_queue_skeleton.py NEW" test-first="false" budget="~2.5k" skippable="false">
  <objective>Ship the `db/queue.py` skeleton — typed dequeue/enqueue signatures whose dequeue SQL uses `SELECT … FOR UPDATE SKIP LOCKED` against `task_queue` — so a structural unit test asserts the SKIP-LOCKED clause and the signatures exist (skeleton; consumption behavior is M2).</objective>
  <context>roadmap §M1 (scope: `db/queue.py` skeleton); design.md §Approach (worker drains a Postgres queue table via `SELECT … FOR UPDATE SKIP LOCKED`) + §"Data model — DDL sketch" (`task_queue(id, run_id, status, locked_by, locked_at)`) + §"Proposed source tree" (db/queue.py "SKIP LOCKED"). BC1. Reuses M1-T01 package + M1-T02 task_queue model. Pure structural skeleton — no RED; the behavioral queue test is M2. stack-python (mypy strict, no import-time side effects).</context>
  <steps>1. `db/queue.py`: `enqueue(session, run_id) -> UUID` and `dequeue(session, worker_id) -> Row | None` typed signatures. 2. `dequeue` builds the `SELECT … FROM task_queue WHERE status='pending' … FOR UPDATE SKIP LOCKED LIMIT 1` statement (SQLAlchemy text/construct) and sets locked_by/locked_at — the claim-loop body may raise `NotImplementedError` for M2 to complete, but the SQL string is present. 3. No import-time side effects. 4. `tests/unit/db/test_queue_skeleton.py`: assert `queue.dequeue`/`queue.enqueue` exist with the typed signatures and the compiled/emitted SQL text contains `FOR UPDATE SKIP LOCKED`. 5. Types on every signature (mypy strict on `src/litmus/db/queue.py`).</steps>
  <verify>cd litmus && uv run pytest tests/unit/db/test_queue_skeleton.py -q && uv run ruff check src/litmus/db/queue.py && uv run mypy src/litmus/db/queue.py</verify>
  <done>Skeleton test green (signatures present, SKIP-LOCKED SQL asserted); append this verify line to plan/verified.list; commit `feat(db): task_queue SKIP-LOCKED consumer skeleton (M1-T08)`.</done>
</task>
</content>
