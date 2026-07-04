# Plan M4e: litmus-impl-plan — Run-report skeleton + cross-model table
Budget: ~15k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4a (paired stats + per-slice verdict), M4b/M4c (ChangeSet gate verdicts), M2 (run_result cost/latency)
Requirements: R23 (Run report verdict-first, aggregate collapsed + labeled navigation-only), R18 (cross-model quality/cost/latency table + paired conclusion)
DoD: DoD 3 (U4)

R → task → TC map:
- R23 → M4-T09 (api/services/report_render.py, web/templates/run_report.html, api/routers/reports.py) → TC-M4-23 (per-slice verdicts lead; aggregate collapsed at end, titled navigation-only; paired Δ+CI is the sole comparison column)
- R18 → M4-T10 (stats/crossmodel.py, web/templates/crossmodel_table.html) → TC-M4-18 (single table quality/cost/latency columns + paired difference conclusion)

Task order (wave=1):
1. M4-T09r → M4-T09: the verdict-first Run-report skeleton assembles per-slice verdicts (M4a); build first.
2. M4-T10r → M4-T10: cross-model table reuses the report assembler + paired stats. Depends on M4-T09.

Non-negotiables (statistical discipline into the layout, spec §5.2/§8.4):
- Report order: (1) per-non_negotiable-slice×dimension verdicts (paired conclusion + effect size + verdict
  stamp), (2) anomalies, (3) full matrix with the aggregate row moved to the END, collapsed, titled
  "aggregate (navigation only, not the decision basis)".
- Any two configs side-by-side MUST carry a paired Δ (Δ+CI+significance) as the SOLE comparison column; two
  bare CIs adjacent without a Δ column is forbidden. Tests assert on rendered structure (deterministic fixtures).

<task id="M4-T09r" status="pending" files="litmus/tests/integration/test_run_report.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert the Run report renders per-slice verdicts first and the aggregate collapsed at the end titled navigation-only.</objective>
  <context>R23; spec §8.4 + §5.2; design.md §"API surface"; test-cases TC-M4-23. Author: test-engineer. Deterministic result fixture, no DB writes beyond rolled-back fixture.</context>
  <steps>1. Register TC-M4-23 RED. 2. Render report from a fixed result set; assert per-non_negotiable-slice verdict block precedes the matrix. 3. Assert aggregate row is last, collapsed, title contains "navigation only". 4. Assert side-by-side comparison exposes a paired Δ column and no two bare CIs without Δ. 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_run_report.py -q</verify>
  <done>Fails for the right reason; TC row RED; commit `test(web): RED verdict-first run report (M4-T09r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T09" status="pending" files="litmus/src/litmus/api/services/report_render.py NEW, litmus/src/litmus/web/templates/run_report.html NEW, litmus/src/litmus/api/routers/reports.py NEW, litmus/tests/integration/test_run_report.py"
      test-first="true" budget="~6k">
  <objective>Implement the read-only verdict-first Run-report skeleton: per-slice verdicts lead, paired Δ is the sole comparison column, aggregate collapsed at end.</objective>
  <context>R23; spec §8.4 + §5.2; design.md §"Approach" SSR Jinja/htmx; test-cases TC-M4-23. Consumes M4a slice_verdicts + paired_diff.</context>
  <steps>1. report_render.py: `render_run_report(result)` → ordered sections (verdicts, anomalies, matrix-with-aggregate-last). 2. run_report.html: Jinja skeleton, aggregate row collapsed + navigation-only title; paired Δ column only. 3. routers/reports.py: `GET /runs/{id}/report` (read-only, no write/abort control). 4. Make M4-T09r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_run_report.py -q && uv run ruff check src/litmus/api/services/report_render.py src/litmus/api/routers/reports.py</verify>
  <done>R23 scenario passes; TC-M4-23 GREEN; append verify to plan/verified.list; commit `feat(web): verdict-first run-report skeleton (M4-T09)`.</done>
</task>

<task id="M4-T10r" status="pending" files="litmus/tests/integration/test_crossmodel.py NEW"
      test-first="true" budget="~2k">
  <objective>RED: assert a cross-model run renders one table with quality/cost/latency columns plus a paired-difference conclusion.</objective>
  <context>R18 (DoD 3); spec §1.2 F7 + §5.1 rule 8; design.md §"Data model" run_result cost/latency; test-cases TC-M4-18. Author: test-engineer. Deterministic multi-model fixture.</context>
  <steps>1. Register TC-M4-18 RED. 2. Fixture: one standard, two candidate models with run_results. 3. Assert a single table has quality, cost, latency columns for both models. 4. Assert a paired difference verdict (Δ+CI+significance) accompanies the table. 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_crossmodel.py -q</verify>
  <done>Fails for the right reason; TC row RED; commit `test(stats): RED cross-model paired table (M4-T10r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T10" status="pending" files="litmus/src/litmus/stats/crossmodel.py NEW, litmus/src/litmus/web/templates/crossmodel_table.html NEW, litmus/tests/integration/test_crossmodel.py"
      test-first="true" budget="~5k">
  <objective>Implement cross-model measurement producing one quality/cost/latency table with a paired-difference conclusion.</objective>
  <context>R18 (DoD 3, U4); spec §1.2 F7 + §5.1 rule 8; design.md §"stats/"; test-cases TC-M4-18. Reuses M4a paired_diff + M4e report assembler.</context>
  <steps>1. crossmodel.py: `cross_model_table(standard, runs)` aggregates quality/cost/latency per model + `paired_diff` conclusion. 2. crossmodel_table.html: single table, paired Δ column. 3. Expose via the report router fragment (read-only). 4. Make M4-T10r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_crossmodel.py -q && uv run ruff check src/litmus/stats/crossmodel.py</verify>
  <done>R18 DoD 3 scenario passes; TC-M4-18 GREEN; append verify to plan/verified.list; commit `feat(stats): cross-model quality/cost/latency + paired table (M4-T10)`.</done>
</task>
