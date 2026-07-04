# Plan M4d: litmus-impl-plan — layered smoke triggering + weekly canary
Budget: ~14k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4b (regression dispatch service), M2 exit (runner + fingerprint + run progress cost_so_far)
Requirements: R16 (smoke-before-full + cost always visible), R15 (weekly canary detects silent provider upgrade → regression trigger)

R → task → TC map:
- R16 → M4-T07 (runner/scheduler.py, services/regression.py) → TC-M4-16a (small diff → smoke slice runs first, full only on smoke pass), TC-M4-16b (cost figure present on report)
- R15 → M4-T08 (workers/canary_worker.py, services/canary.py) → TC-M4-15 (fingerprint/behavior drift → drift flagged + regression trigger raised)

Task order (wave=1):
1. M4-T07r → M4-T07: layered smoke gate reshapes how regression dispatches (M4b); build before canary.
2. M4-T08r → M4-T08: weekly canary raises a model-change trigger that reuses the M4b open_changeset path. Depends on M4-T07 only for shared scheduler helpers; independent otherwise.

Non-negotiables: for a small diff the smoke slice runs FIRST and full regression starts ONLY on smoke
pass; cumulative cost is surfaced on every Run/report payload (design GET /runs/{id}/progress cost_so_far).
Canary is a deterministic scheduled check (fixed fixture provider response) — no live provider calls in tests.

<task id="M4-T07r" status="pending" files="litmus/tests/integration/test_smoke_layering.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert a small diff runs the smoke slice first and only proceeds to full regression on smoke pass, and that cost_so_far is surfaced.</objective>
  <context>R16; spec §10 layered triggering + §5.2, §8.4; design.md §"API surface" progress payload; test-cases TC-M4-16a, TC-M4-16b. Author: test-engineer. Ephemeral DB fixture, stubbed runner.</context>
  <steps>1. Register TC-M4-16a/16b RED. 2. Small diff ChangeSet: assert smoke slice dispatched before full; full not enqueued until smoke passes. 3. Assert smoke fail → full never runs. 4. Assert progress/report payload includes cost_so_far. 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_smoke_layering.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(runner): RED smoke-before-full + cost surface (M4-T07r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T07" status="pending" files="litmus/src/litmus/runner/scheduler.py NEW, litmus/src/litmus/api/services/regression.py, litmus/tests/integration/test_smoke_layering.py"
      test-first="true" budget="~5k">
  <objective>Implement layered triggering: smoke slice first for small diffs, full regression only on smoke pass, with cumulative cost surfaced.</objective>
  <context>R16; spec §10 + §5.2 + §8.4; design.md §"API surface"; test-cases TC-M4-16a/16b.</context>
  <steps>1. scheduler.py: `plan_regression(diff)` → for small diff emit a smoke-slice job then a gated full job. 2. Full job enqueues only after smoke result passes; smoke fail short-circuits the ChangeSet. 3. Ensure cost_so_far aggregated from run_result and included in progress/report payload. 4. Wire into services/regression.py open_changeset. 5. Make M4-T07r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_smoke_layering.py -q && uv run ruff check src/litmus/runner/scheduler.py src/litmus/api/services/regression.py</verify>
  <done>R16 scenarios pass; TC-M4-16a/16b GREEN; append verify to plan/verified.list; commit `feat(runner): layered smoke-before-full + cost surfacing (M4-T07)`.</done>
</task>

<task id="M4-T08r" status="pending" files="litmus/tests/integration/test_canary.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert the weekly canary flags a fingerprint/behavior drift and raises a model-change regression trigger.</objective>
  <context>R15; spec §5.1 canary row + §10 judge drift; test-cases TC-M4-15. Author: test-engineer. Fixed fixture provider response (deterministic), ephemeral DB.</context>
  <steps>1. Register TC-M4-15 RED. 2. Seed a baselined fingerprint; canary run against a fixture whose behavior differs. 3. Assert drift flagged and a model-change ChangeSet trigger raised (reuses open_changeset). 4. Assert no drift → no trigger. 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_canary.py -q</verify>
  <done>Fails for the right reason; TC row RED; commit `test(regression): RED weekly canary drift trigger (M4-T08r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T08" status="pending" files="litmus/src/litmus/api/services/canary.py NEW, litmus/src/litmus/workers/canary_worker.py NEW, litmus/tests/integration/test_canary.py"
      test-first="true" budget="~5k">
  <objective>Implement the weekly canary that detects silent provider upgrades (fingerprint/behavior drift) and raises a regression trigger.</objective>
  <context>R15; spec §5.1 + §10; design.md §"Risks" judge drift + §"Affected components" WK; test-cases TC-M4-15.</context>
  <steps>1. canary.py: `run_canary(fingerprint)` compares fixture behavior vs baselined expectation → drift bool + component diff. 2. On drift → `open_changeset(model_change_trigger)` (M4b). 3. canary_worker.py: weekly-schedulable entry draining a canary job (no live cron in test; invoked directly). 4. Make M4-T08r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_canary.py -q && uv run ruff check src/litmus/api/services/canary.py src/litmus/workers/canary_worker.py</verify>
  <done>R15 scenario passes; TC-M4-15 GREEN; append verify to plan/verified.list; commit `feat(regression): weekly canary drift → trigger (M4-T08)`.</done>
</task>
