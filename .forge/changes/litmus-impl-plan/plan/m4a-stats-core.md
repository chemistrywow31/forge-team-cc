# Plan M4a: litmus-impl-plan — statistical discipline core (stats/)
Budget: ~15k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M3 exit (calibrated judge + gold set), M2 exit (baseline ledger + run/run_result)
Requirements: R14 (paired-only, overlapping-CI forbidden, per-slice verdict, n≈246/bootstrap, CI-per-score, K=3)

R → task → TC map:
- R14 → M4-T01 (paired.py, ci.py) → TC-M4-14a (paired-only / overlapping-CI forbidden), TC-M4-14c (CI on every score)
- R14 → M4-T02 (bootstrap.py, resampling.py) → TC-M4-14b (n<100 → bootstrap), TC-M4-14d (K=3 default), TC-M4-14e (per-slice verdict is the gate)

Task order (wave=1):
1. M4-T01r → M4-T01: paired difference + CI primitives first — every downstream gate/report consumes them.
2. M4-T02r → M4-T02: bootstrap + K-resampling build on paired/CI; n<100 path and per-item variance reduction. Depends on M4-T01 (shares the score/CI dataclass).

Statistical discipline (non-negotiable, all deterministic — fixed seeds/fixtures, NO live judge calls):
paired-difference comparison ONLY; overlapping-CI comparison is a hard error; every reported score
carries a CI; n<100 auto-routes to bootstrap; K-resampling default K=3; per-slice verdict is the gate,
aggregate is navigation-only. Each behavior has a fixed-seed unit oracle.

<task id="M4-T01r" status="pending" files="litmus/tests/unit/test_paired.py NEW, litmus/tests/unit/test_ci.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: failing unit tests pin paired-difference-only comparison, CI on every score, and the overlapping-CI-forbidden guard.</objective>
  <context>R14; design.md §"Data model" run_result, spec §5.2; test-cases TC-M4-14a, TC-M4-14c. Author: test-engineer (register rows in test-cases.md first).</context>
  <steps>1. Register TC-M4-14a/14c in .forge/changes/litmus-impl-plan/test-cases.md as RED. 2. test_paired.py: fixed-seed paired sample → asserts paired Δ + CI + significance returned; assert a helper rejects two-independent-CI comparison with a raised error. 3. test_ci.py: asserts every ScoreResult exposes a CI (lower,upper) and bare-mean-without-CI construction raises. 4. Run; paste failure tail proving import/assertion gap.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_paired.py tests/unit/test_ci.py -q</verify>
  <done>Both files fail for the right reason (missing module/behavior); TC rows RED; commit `test(stats): RED paired+CI discipline (M4-T01r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T01" status="pending" files="litmus/src/litmus/stats/paired.py NEW, litmus/src/litmus/stats/ci.py NEW, litmus/tests/unit/test_paired.py, litmus/tests/unit/test_ci.py"
      test-first="true" budget="~6k">
  <objective>Implement paired-difference test + confidence-interval primitive so paired Δ is the sole comparison path and every score carries a CI.</objective>
  <context>R14; design.md §"Approach" (scipy + custom paired module), spec §5.2 rule 5; test-cases TC-M4-14a, TC-M4-14c.</context>
  <steps>1. ci.py: `ScoreResult(mean, ci_lower, ci_upper, n)` dataclass; constructor requires CI (no bare-mean). 2. paired.py: `paired_diff(a: list, b: list) -> PairedResult(delta, ci, p_value, significant)` using scipy paired test, deterministic. 3. Add `compare(...)` that ONLY accepts paired input and raises `OverlappingCIComparisonError` if asked to compare two independent CIs. 4. Make M4-T01r green. 5. ruff+mypy clean on new files.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_paired.py tests/unit/test_ci.py -q && uv run ruff check src/litmus/stats/paired.py src/litmus/stats/ci.py</verify>
  <done>R14 paired-only+CI scenarios pass; TC-M4-14a/14c GREEN; append verify to plan/verified.list; commit `feat(stats): paired-difference + CI-per-score (M4-T01)`.</done>
</task>

<task id="M4-T02r" status="pending" files="litmus/tests/unit/test_bootstrap.py NEW, litmus/tests/unit/test_resampling.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: pin n<100 → bootstrap routing, K=3 default resampling, and per-slice-verdict-is-the-gate selection.</objective>
  <context>R14; spec §5.2 (n≈246 default, n<100 bootstrap, K=3); test-cases TC-M4-14b, TC-M4-14d, TC-M4-14e. Author: test-engineer.</context>
  <steps>1. Register TC-M4-14b/14d/14e RED. 2. test_bootstrap.py: fixed-seed slice n=80 asserts bootstrap path chosen (not normal-approx) and CI reproducible under the seed. 3. test_resampling.py: asserts default K=3 and that gate verdict is computed per-slice (aggregate flagged navigation-only). 4. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_bootstrap.py tests/unit/test_resampling.py -q</verify>
  <done>Both fail for the right reason; TC rows RED; commit `test(stats): RED bootstrap+K=3+per-slice (M4-T02r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T02" status="pending" files="litmus/src/litmus/stats/bootstrap.py NEW, litmus/src/litmus/stats/resampling.py NEW, litmus/tests/unit/test_bootstrap.py, litmus/tests/unit/test_resampling.py"
      test-first="true" budget="~6k">
  <objective>Implement bootstrap CI (auto for n<100), K-resampling (default 3), and per-slice verdict selection with aggregate marked navigation-only.</objective>
  <context>R14; spec §5.2; design.md §"stats/" resampling.py (K=3); test-cases TC-M4-14b/14d/14e.</context>
  <steps>1. bootstrap.py: `bootstrap_ci(samples, seed)` deterministic; `choose_method(n)` returns bootstrap when n<100 else normal. 2. resampling.py: `resample(items, k=3)` default K=3; `slice_verdicts(results) -> {slice: verdict}` plus `aggregate(..., decisional=False)`. 3. Make M4-T02r green (reuse ci.py/paired.py). 4. ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_bootstrap.py tests/unit/test_resampling.py -q && uv run ruff check src/litmus/stats/bootstrap.py src/litmus/stats/resampling.py</verify>
  <done>R14 bootstrap/K=3/per-slice scenarios pass; TC-M4-14b/14d/14e GREEN; append verify to plan/verified.list; commit `feat(stats): bootstrap + K=3 resampling + per-slice verdict (M4-T02)`.</done>
</task>
