# Plan M5-02: litmus-impl-plan — historical replay engine + replay report page (R17 / DoD 4)
Budget: ~15k ≤ 50% usable ctx (32K) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4 exit (Run-report render assembler `report_render.py` + event stream — M5 fires `replay ready`) + M1 StandardVersion state machine (publish transition guard). This file = plan-02 of the M5 plan-NN set (after plan-01 `m5-reports-a11y-acceptance.md`, which owned M5-T01…M5-T02).
Milestone task-ID range: M5-T01…M5-T39 (roadmap §3). This file consumes M5-T03…M5-T04 (+ RED suffixes).
Requirements (this file): R17. DoD (this file): DoD 4 (U5).

## R → task → TC map
- R17 (engine + publish-gating) → M5-T03 (`replay/backtest.py`, `api/routers/replay.py`, `statemachine/standard_version_sm.py` publish guard) → TC-R17-1 (N-day flip report: flip rate + flip distribution + interception-rate change), TC-R17-2 (publish blocked until replay produced). Master row: TC-036.
- R17 (report page) → M5-T04 (`web/templates/replay_report.html`, `api/services/report_render.py`, `api/routers/replay.py`) → TC-R17-3 (direction-split first screen PASS→FAIL / FAIL→PASS with counts+bases; slice-level flip distribution; drill-down to per-case old/new verdict+reasoning). Drill row: TC-044 (U5).

## Task order (topological; wave=1)
1. M5-T03r → M5-T03: the backtest engine + publish-gating is the data source; build first.
2. M5-T04r → M5-T04: the replay report page renders the engine's output; depends on M5-T03.

Note (RED/verified.list): per dispatch, RED verifies are NEVER appended to `plan/verified.list`; only the GREEN impl task appends its verify line (the RED and impl verify are the same pytest command — appending once, at GREEN, is sufficient and idempotent). Diverges intentionally from plan-01 M5-T01r/T02r wording; flagged to conductor.

<task id="M5-T03r" status="pending" files="tests/integration/test_replay.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing integration test proves a 30-day replay report (flip rate + flip distribution + interception-rate change) is produced and that publish is blocked until it exists.</objective>
  <context>R17, DoD 4; spec §5.3 (歷史回放) + §1.2 F6; design.md §"CLI command map" (`replay --window 30d`) + §"Data model" run_result; test-cases TC-R17-1, TC-R17-2 (register in test-cases.md, Status RED) referencing master TC-036. Author: test-engineer. Ephemeral DB fixture (create+seed+rollback), no live provider — old/new verdicts from a deterministic scored fixture.</context>
  <steps>1. Register TC-R17-1..2 (Status RED). 2. Seed a StandardVersion in `approved_direction` + a fixture of N production output samples scored by old and new standard. 3. Assert `run_replay(version, window_days=30)` returns flip_rate, flip_distribution (per-slice), and interception_rate_change. 4. Assert PASS→FAIL and FAIL→PASS counts are both present with their bases. 5. Assert a publish attempt with NO replay record is refused (illegal/guarded) and succeeds only after the replay exists. 6. Confirm the suite FAILS for the right reason (backtest/guard absent); paste failure tail in the commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_replay.py -q</verify>
  <done>TC-R17-1..2 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(replay): RED 30-day flip report + publish-gating (M5-T03r)`.</done>
</task>

<task id="M5-T03" status="pending" files="src/litmus/replay/backtest.py NEW, src/litmus/api/routers/replay.py NEW, src/litmus/statemachine/standard_version_sm.py, tests/integration/test_replay.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the N-day historical replay engine and wire a publish-gating guard so a StandardVersion cannot publish until its impact replay report exists (R17, DoD 4, U5).</objective>
  <context>R17, DoD 4; spec §5.3 + §1.2 F6; design.md §"Proposed source tree" replay/backtest.py + §"CLI command map" `replay --window 30d`; makes TC-R17-1..2 GREEN. Guard is system-computed (R2 — never human-asserted); publish transition consumes the replay-exists precondition.</context>
  <steps>1. backtest.py: `run_replay(standard_version, window_days=30)` samples the last N days of production output, scores each under old + new standard, and computes flip_rate, per-slice flip_distribution, interception_rate_change; persist a replay report record. 2. Add PASS→FAIL / FAIL→PASS split with counts + bases in the returned structure. 3. In standard_version_sm.py add a system-computed publish guard: `approved_direction → published` requires a completed replay report for that version (block otherwise). 4. routers/replay.py: `POST /replay {version, window}` + `GET /replay/{version}` (CLI+Web same payload, R21). 5. Map `litmus replay --window 30d` to the same payload. 6. Run pytest + ruff to confirm GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_replay.py -q && uv run ruff check src/litmus/replay/backtest.py src/litmus/api/routers/replay.py</verify>
  <done>TC-R17-1..2 GREEN; 30-day replay produced + publish blocked until it exists (U5); append this verify line to plan/verified.list; commit `feat(replay): N-day flip report engine + publish-gating (M5-T03)`.</done>
</task>

<task id="M5-T04r" status="pending" files="tests/integration/test_replay_report_page.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing test proves the replay report page leads with a direction-split first screen and drills down to per-case old/new verdict + reasoning.</objective>
  <context>R17; spec §8.4 (回放報告首屏方向拆列); design.md §"Approach" SSR Jinja/htmx; test-cases TC-R17-3 (register RED) referencing drill TC-044. Author: test-engineer. Deterministic replay-report fixture, no DB writes beyond rolled-back fixture.</context>
  <steps>1. Register TC-R17-3 (Status RED). 2. Render the page from a fixed replay report; assert the first screen shows PASS→FAIL and FAIL→PASS as separate columns, each with count + base. 3. Assert a slice-level flip distribution block follows. 4. Assert a drill-down path rate → case list → single-case old/new verdict + reasoning side-by-side exists. 5. Confirm the suite FAILS for the right reason (template/route absent); paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_replay_report_page.py -q</verify>
  <done>TC-R17-3 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(web): RED direction-split replay report page (M5-T04r)`.</done>
</task>

<task id="M5-T04" status="pending" files="src/litmus/web/templates/replay_report.html NEW, src/litmus/api/services/report_render.py, src/litmus/api/routers/replay.py, tests/integration/test_replay_report_page.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the read-only replay report page: direction-split first screen, slice-level flip distribution, and rate→case→single-case old/new verdict+reasoning drill-down (R17, U5).</objective>
  <context>R17, DoD 4; spec §8.4 first-screen direction split + drill-down; design.md §"Approach" SSR; reuses M4e `report_render.py` assembler; makes TC-R17-3 GREEN. Read-only page (no write/abort control, R22).</context>
  <steps>1. Extend report_render.py with `render_replay_report(report)` → ordered sections (direction-split summary, slice flip distribution, case list). 2. replay_report.html: first screen = PASS→FAIL and FAIL→PASS columns with counts + bases; then per-slice flip distribution. 3. Add drill-down: rate → case list → `GET /replay/{version}/case/{id}` fragment rendering old/new verdict + reasoning side-by-side. 4. Wire the fragment route in routers/replay.py (read-only). 5. Make M5-T04r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_replay_report_page.py -q && uv run ruff check src/litmus/api/services/report_render.py src/litmus/api/routers/replay.py</verify>
  <done>TC-R17-3 GREEN; direction-split first screen + slice distribution + case drill-down render (U5); append this verify line to plan/verified.list; commit `feat(web): direction-split replay report page (M5-T04)`.</done>
</task>
