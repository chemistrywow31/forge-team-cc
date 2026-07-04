# Plan M4b: litmus-impl-plan — ChangeSet state machine + trigger matrix
Budget: ~15k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4a (stats primitives), M2 exit (baseline ledger + runner dispatch + fingerprint), M1 (changeset table from baseline migration)
Requirements: R13 (any tracked change → open ChangeSet + full regression vs baseline + paired diff), R3 (structural: non_negotiable failed = terminal, no override edge), R4 (structural: degraded reaches approved only via dual-sign guard)

R → task → TC map:
- R3 → M4-T03 (changeset_sm.py) → TC-M4-03a (non_negotiable degrade → failed terminal), TC-M4-03b (no approve edge from failed / structural)
- R4 → M4-T03 (changeset_sm.py) → TC-M4-04a (degraded→approved edge exists only through dual-sign guard hook)
- R13 → M4-T04 (services/regression.py, routers/changesets.py) → TC-M4-13a (prompt diff opens ChangeSet + dispatches regression vs current Baseline), TC-M4-13b (paired difference per-slice result produced)

Task order (wave=1):
1. M4-T03r → M4-T03: the ChangeSet state machine defines the legal graph FIRST; the no-override
   structural guarantee (R3) and the dual-sign-gated degraded→approved edge (R4) are pure structure.
2. M4-T04r → M4-T04: trigger matrix + regression dispatch consume the SM and M4a stats; depends on M4-T03.

Structural non-negotiables:
- The SM transition table MUST contain NO edge `failed → approved` and NO other path a non_negotiable-
  failed ChangeSet can take to `approved`. Proven by a table-introspection unit test, not a runtime path.
- `degraded → approved` exists but is gated by a `dual_sign` predicate hook (implemented in M4c); the SM
  test asserts the edge requires that predicate and is unreachable without it.

<task id="M4-T03r" status="pending" files="litmus/tests/unit/test_changeset_sm.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert the ChangeSet SM legal graph — non_negotiable failure is terminal with no approve edge, degraded→approved is dual-sign-gated only.</objective>
  <context>R3, R4; design.md §"statemachine/" changeset_sm.py, spec §4.2 graph; test-cases TC-M4-03a, TC-M4-03b, TC-M4-04a. Author: test-engineer.</context>
  <steps>1. Register TC-M4-03a/03b/04a RED. 2. Enumerate the SM transition table; assert `("failed","approved")` absent and `failed` has no outgoing edges (terminal). 3. Assert a non_negotiable-degrade regression outcome maps to `failed` (never `degraded`). 4. Assert `("degraded","approved")` requires a `dual_sign` guard predicate (edge rejected when predicate absent/false). 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_changeset_sm.py -q</verify>
  <done>Fails for the right reason (module/edges missing); TC rows RED; commit `test(statemachine): RED changeset no-override + dual-sign gate (M4-T03r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T03" status="pending" files="litmus/src/litmus/statemachine/changeset_sm.py NEW, litmus/tests/unit/test_changeset_sm.py"
      test-first="true" budget="~5k">
  <objective>Implement the ChangeSet state machine per spec §4.2 with failed as a no-override terminal and a dual-sign-gated degraded→approved edge.</objective>
  <context>R3, R4; spec §4.2 (opened→regression_running→passed|failed|degraded; degraded→approved dual-sign; failed terminal); design.md §"statemachine/"; test-cases TC-M4-03a/03b/04a.</context>
  <steps>1. Define states + transition table as data (introspectable). 2. `classify(regression_result)`: non_negotiable regression → `failed` (terminal); general-only → `degraded`; none → `passed`. 3. Guard `degraded→approved` behind a `dual_sign` predicate parameter; `passed→approved` behind engineer-confirm; `approved→applied`. 4. No code path from `failed`. 5. Make M4-T03r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_changeset_sm.py -q && uv run ruff check src/litmus/statemachine/changeset_sm.py</verify>
  <done>R3/R4 structural scenarios pass; TC-M4-03a/03b/04a GREEN; append verify to plan/verified.list; commit `feat(statemachine): changeset gate SM, no-override terminal (M4-T03)`.</done>
</task>

<task id="M4-T04r" status="pending" files="litmus/tests/integration/test_trigger_regression.py NEW"
      test-first="true" budget="~3k">
  <objective>RED: assert a declared prompt diff opens a ChangeSet and dispatches a full regression vs the current Baseline yielding a paired per-slice result.</objective>
  <context>R13; spec §5.1 trigger matrix + §5.2; design.md §"API surface"; test-cases TC-M4-13a, TC-M4-13b. Author: test-engineer. Uses ephemeral/rolled-back DB fixture (idempotent).</context>
  <steps>1. Register TC-M4-13a/13b RED. 2. Fixture seeds a baselined fingerprint + frozen Baseline. 3. `POST /changesets` with a prompt diff asserts a ChangeSet opens in `regression_running` and a regression Run vs current Baseline is enqueued. 4. Assert the produced result carries paired Δ + CI per slice (from M4a). 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_trigger_regression.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(regression): RED trigger→ChangeSet→paired regression (M4-T04r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T04" status="pending" files="litmus/src/litmus/api/services/regression.py NEW, litmus/src/litmus/api/routers/changesets.py NEW, litmus/src/litmus/api/schemas/changesets.py NEW, litmus/tests/integration/test_trigger_regression.py"
      test-first="true" budget="~6k">
  <objective>Implement the trigger matrix + regression dispatch: any tracked change opens a ChangeSet, dispatches full regression vs the current Baseline, and computes a paired per-slice result.</objective>
  <context>R13; spec §5.1 (prompt/model/rubric/judge/dataset triggers), §5.2; design.md §"API surface" + §"Data model" changeset/baseline; test-cases TC-M4-13a/13b. Consumes M4a stats + M2 runner+baseline.</context>
  <steps>1. schemas/changesets.py: ChangeSet open request (diff kind + payload) + status/result response. 2. services/regression.py: `open_changeset(diff)` classifies trigger, enqueues a full-regression Run vs current Baseline, and on completion computes `paired_diff` per slice (M4a) → `changeset_sm.classify`. 3. routers/changesets.py: `POST /changesets` (open, single id), `GET /changesets/{id}` (status+result). 4. Make M4-T04r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_trigger_regression.py -q && uv run ruff check src/litmus/api/services/regression.py src/litmus/api/routers/changesets.py</verify>
  <done>R13 scenarios pass; TC-M4-13a/13b GREEN; append verify to plan/verified.list; commit `feat(api): trigger matrix + regression dispatch vs baseline (M4-T04)`.</done>
</task>
