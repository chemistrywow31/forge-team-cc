# Design: litmus-impl-plan

Design of the Litmus system to be built by the downstream team, plus the planning-package
deliverable inventory. C4-consistent with source spec §6. Requirement ids reference `spec-delta.md`.

## Approach (chosen)

**Deliberately boring monolith + worker, single Postgres, single VM + Docker Compose.** One FastAPI
process serves the Core API (state machines, RACI constraints, trigger matrix, evidence-receipt
guard, SSR Jinja/htmx pages) and a separate worker process (same codebase) drains a Postgres queue
table via `SELECT … FOR UPDATE SKIP LOCKED` to execute evaluation Runs (judge calls, statistics).
PostgreSQL 16 is the single store for the domain model, the append-only SHA-256 audit chain, the
job queue, and JSONB spec bodies. The runner core stays thin (<300 lines) behind a Provider Adapter
layer (Anthropic / OpenAI / OpenAI-compatible). Enforcement lives only at the API/DB layer so CLI
and Web have no defense gap (R21). Async progress is polling, not SSE (BC3).

Rationale: every "heavier" option (Kafka, k8s, vector DB, full SPA) was rejected in the source spec
under the pragmatism rule as "a simpler option is proven sufficient"; the DB-as-queue and
DB-as-audit-ledger choices are load-bearing for the fingerprint/audit IP (§6.2, §7).

## Alternatives rejected (one line each)

- MongoDB store — loses DB-level `approved_by≠produced_by`, `FOR UPDATE SKIP LOCKED` queue, relational paired-stats; needs replica set for txns (owner ruling 2).
- Kafka/RabbitMQ queue — evaluation is batch work; a Postgres queue table is sufficient and keeps one store (§6.2).
- Dedicated vector DB — contamination embeddings computed once and stored in a column; no vector DB warranted (§6.2).
- Full React SPA — no client-state widget need; bus-factor after 0.5-FTE contractor leaves; client rendering creates a "what-you-see ≠ what-is-recorded" second truth source (D-3, §7).
- SSE for progress — under a DB-queue architecture the event source is still DB polling; SSE adds no truth, only plumbing (BC3, §7).
- Embedding promptfoo as the runner engine — couples versioning/audit granularity to its config format; instead import/export promptfoo config for migration and keep red-teaming on promptfoo directly (§7).
- Fifth standalone annotation workbench page / Label Studio — volume doesn't justify it and Label Studio breaks provenance + hash chain (§8.1).

## Affected components (C4 — new system, from spec §6.2)

Containers: `UI` (four-page SSR governance + one label form), `CLI` (litmus), `API` (FastAPI
monolith: state machines, RACI, trigger matrix, receipt guard), `WK` (Runner workers: eval
execution, judge calls, statistics), `DB` (PostgreSQL: domain + audit chain + queue), `FS` (object
store / filesystem: Run artifacts, replay reports). `ADP` Provider Adapter → Anthropic / OpenAI /
OpenAI-compatible. External: LLM providers, Git (spec/prompt version control), CI/CD, Langfuse/
LangSmith (production sampling source).

## Proposed source tree (`litmus/`)

```
litmus/
  pyproject.toml            # uv + ruff + mypy(strict on new) + pytest
  Dockerfile                # multi-stage: api + worker share image, differ by CMD
  docker-compose.yml        # api, worker, postgres:16, volume for FS/object store
  Makefile                  # dev targets (bootstrap, migrate, seed, run-api, run-worker, test)
  scripts/
    dev-bootstrap.sh        # uv sync, create db, migrate, seed synthetic standard
    migrate.sh · seed-synthetic-standard.py · run-api.sh · run-worker.sh
  src/litmus/
    config.py
    domain/                 # dataclasses/pydantic entities per §3
    statemachine/           # standard_version_sm.py, changeset_sm.py (guards; skip = impossible)
    db/                     # models.py (SQLAlchemy), migrations/ (alembic), queue.py (SKIP LOCKED)
    api/                    # app.py, routers/{approvals,receipts,runs,standards,replay,baseline,audit},
                            # schemas/ (pydantic request/response = §8.6 contract)
    cli/                    # litmus entrypoint mapping §8.2 verbs to the same API
    runner/                 # runner.py (<300 lines) + adapters/{anthropic,openai,openai_compat}.py
    stats/                  # paired.py, bootstrap.py, resampling.py (K=3), ci.py
    judge/                  # calibration.py (P/R report), pinning
    golden/                 # kappa.py, contamination.py (embedding+memorization), provenance.py
    replay/                 # backtest.py (N-day flip report)
    audit/                  # hashchain.py (SHA-256 prev-link), export.py (verifiable bundle)
    web/                    # jinja templates + htmx + a11y components (diff, verdict, aria-live)
    workers/                # runner_worker.py (queue consumer)
  tests/  unit/ integration/ e2e/
```

## Data model — DDL sketch (Postgres 16; load-bearing constraints only)

- `standard`, `standard_version(state, fingerprint, produced_by, …)` — state ∈ §4.1; transitions guarded in app + CHECK on legal state set.
- `spec_dimension(standard_version_id, name, threshold, non_negotiable bool)`.
- `rubric`, `golden_set(version)`, `golden_item(provenance ENUM(production,expert,synthetic), ground_truth, labels JSONB, kappa)` — provenance NOT NULL; synthetic-share enforced in app (R9).
- `judge_config(fingerprint UNIQUE, model, version, prompt, params)`, `judge_calibration(precision, recall, passed bool)`.
- `target_config(fingerprint UNIQUE, …)`.
- `run(id, fingerprint, status, cost_so_far)`, `run_result(run_id, item_id, verdict, reasoning, cost, latency)`.
- `baseline(fingerprint UNIQUE, standard_version_id, target_config_id, result_set_ref)` — append-only (no UPDATE/DELETE grant).
- `changeset(id, diff JSONB, state, stat_conclusion JSONB)` — state ∈ §4.2.
- `approval(id, subject_id, approved_by, produced_by, evidence_hash, attestation, created_at, CHECK(approved_by <> produced_by))` — R1 oracle.
- `evidence_receipt(id, bundle_hash, fingerprint, viewer, issued_at)` — R5/R6.
- `audit_record(id, seq, prev_hash, this_hash=SHA256(prev_hash||payload), payload JSONB, separation_of_duties bool, sampling_audit)` — append-only; R20 chain.
- `task_queue(id, run_id, status, locked_by, locked_at)` — consumed via `FOR UPDATE SKIP LOCKED`.
- `event(id, kind, subject_id, due_at, delivered_at)` — R26 notifications.

## API surface (§8.6 contract shapes)

- `POST /approvals` `{id, version_token, receipts[], attestation}` → 200 | 422 (names missing receipt/token/attestation) | 409 (conflict actor + time). Single id only; **no batch endpoint** (R5).
- `POST /evidence/receipts` `{changeset_id}` → `{receipt: hash(bundle+fingerprint+viewer+time)}` (R5).
- `GET /runs/{id}/progress` → `{done, total, slice, failed, cost_so_far}` (R16, §8.4).
- List endpoints: pagination/filter/sort params, same payload for CLI + Web (R21).
- Cross-fingerprint compare → refusal payload `{component_diff, suggested_action}` (R19).
- On fingerprint change: receipts voided + pending approvals dismissed (R6).

## CLI command map (§8.2 — same API as Web)

`litmus std new|submit|publish` · `std approve --receipt --fingerprint` · `dataset label --assign`
· `dataset kappa|promote` · `judge calibrate` · `run --target` · `run abort <id>` · `change
open|status` · `change show <id> --evidence` · `replay --window 30d` · `baseline show|verify
<fingerprint>` · `audit export --range`.

## Downstream deliverable inventory (F-3 — what the plan phase must produce)

1. **5 milestone task plans** (XML) mirroring §9.5: W1–2 domain+state machines+RACI(DB)+CLI skeleton;
   W3–4 Runner+Adapter(2 providers)+fingerprint+Baseline ledger; W5–6 golden-set governance
   (label flow/κ/contamination)+judge calibration+**label form** (non-deferrable foundation);
   W7–8 regression gate (trigger matrix+paired stats)+backtest+inbox+Run-report skeleton; W9–10
   standard overview+replay report+audit tab+chain export+**acceptance drill** (AT walkthrough +
   receipt-ritualization check). Each task carries a verify command (R-id oracle).
2. **Progress tracker**: milestone→DoD(§9.6)→R-id traceability matrix + HANDOFF.json/STATE.md
   conventions for the build.
3. **Script skeletons + task specs**: `dev-bootstrap.sh`, `Dockerfile`, `docker-compose.yml`
   (default per phase-1 D-3; final in build).
4. **test-cases.md** registry: every R + 7 DoD + statistical/guard invariant → RED-first case.
5. **Feature docs**: per-capability F1–F8 + CLI ref (§8.2) + UX API contract (§8.6) + a11y (§8.7).

## Risks & mitigations

- **Judge drift** (silent provider upgrade) → fingerprint + weekly canary + meta-regression (R11/R15).
- **Synthetic contamination of golden set** → provenance NOT NULL + ≤40% cap + human-only ground truth (R9/R10).
- **Signing fatigue / rubber-stamp** → receipt guard + attestation + audit sampling tab + cooldown; residual (receipt ritualization) → acceptance-drill escalation to content-quiz attestation (R5, §10).
- **Cost blowup skips regression** → layered smoke-before-full + visible cost column (R16).
- **Self-unauditable tool** → audit chain covers the system's own operations; spec/rubric/prompt in Git (R20, §10).
- **Script-depth expectation gap** → flagged as open question 1 for the spec gate (spec-delta).

## ADR-lite (also appended to `.forge/knowledge/decisions.md`)

- [D-20260704-6] Requirements authored as greenfield `## ADDED` delta, structural invariants as DB/API MUSTs | why: no living Litmus spec, spec's own guards are the oracles | rejected: informal prose (no testable scenario), MUST without scenario (forbidden).
- [D-20260704-7] Postgres-as-queue + Postgres-as-audit-ledger single store | why: batch eval + DB-level duty constraint + one-store simplicity (§6.2/§7) | rejected: Mongo, Kafka, vector DB.
- [D-20260704-8] Enforcement only at API/DB; CLI first-class, Web same payload | why: remove CLI/Web defense gap and "seen≠recorded" second truth source | rejected: UI-layer guards, full SPA.
- [D-20260704-9] Async progress by polling, not SSE | why: DB-queue event source is DB polling anyway (BC3, §7) | rejected: SSE, websockets.
- [D-20260704-10] Scripts shipped as skeleton+task spec, finalized in build | why: final scripts depend on emerged `litmus/` layout | rejected: polished scripts now (fictional layout), no scripts (loses §6.2 deploy shape).

## Three-dimension self-check (model-judged, advisory — NOT the human gate)

- completeness: every F1–F8 + each F-4 structural invariant + a11y NFR + notification is covered by R1–R26; the 7 DoD map to UAT (uat.md). Pass.
- correctness: every scenario names an observable outcome with an external oracle (HTTP status, DB rejection, chain verification, keyboard/AT walkthrough). Pass.
- consistency: checked against `.forge/specs/` (empty — only `.gitkeep`) and the source spec; fixed decisions (BC1–BC8) match owner rulings + §7/§12; no contradiction found. Pass.
