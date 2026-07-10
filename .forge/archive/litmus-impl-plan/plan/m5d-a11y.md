# Plan M5-04: litmus-impl-plan — a11y acceptance components (R25 / WCAG 2.2 AA + APG)
Budget: ~15k ≤ 50% usable ctx (32K) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M5-T04 (replay report page), M5-T05/T06 (overview + audit tab), M4e/M4f (Run report + inbox) — the components retrofit all four governance pages + label form. This file = plan-04 of the M5 plan-NN set.
Milestone task-ID range: M5-T01…M5-T39. This file consumes M5-T07…M5-T08 (+ RED suffixes).
Requirements (this file): R25 (implementation side; DoD 6/7 acceptance drills are homed in plan-05 `m5e-acceptance.md`).

## Machine oracle
a11y verify = axe-core run headless (via `axe-playwright-python`) against the rendered Jinja template inside pytest — deterministic, non-interactive, idempotent (renders template to static HTML, no live server). Zero axe violations of the asserted rules is the pass condition. (pa11y-ci is the equivalent page-level oracle used in plan-05.)

## R → task → TC map
- R25 (static perception) → M5-T07 (`web/templates/components/diff.html`, `web/templates/components/verdict.html`, `web/static/css/a11y.css`, `web/static/js/diff-nav.js`) → TC-R25-1 (diff: `<ins>/<del>` semantic + per-line +/− prefix + shading + icon — triple signal, not color alone; side-by-side/unified dual mode, unified default for AT/narrow; "jump to next change" key), TC-R25-2 (verdict triple-encoded text+icon+color; regression = value+▼). Master row: TC-039.
- R25 (dynamic interaction) → M5-T08 (`web/templates/components/live_region.html`, `web/templates/components/prg_form.html`, `web/static/js/focus-landing.js`) → TC-R25-3 (`aria-live=polite` announces run-complete / approval-arrived / guard-met), TC-R25-4 (approval-class actions are full-page PRG with defined focus landing per htmx swap; no enable condition depends on scroll position or dwell time). Master row: TC-038.

## Task order (topological; wave=1)
1. M5-T07r → M5-T07: static perception primitives (diff + verdict) are reused by every page; build first.
2. M5-T08r → M5-T08: dynamic-interaction primitives (aria-live + PRG + focus) layer onto the pages; depends on M5-T07 shared css/js.

Note (RED/verified.list): per dispatch, RED verifies are NEVER appended to `plan/verified.list`; only the GREEN impl task appends its verify line.

<task id="M5-T07r" status="pending" files="tests/a11y/test_diff_verdict_a11y.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing axe/structure test proves the diff and verdict components encode add/del and PASS/FAIL by prefix+shading+icon+text (not color alone) and expose a jump-to-next-change key.</objective>
  <context>R25; spec §8.7 (diff 三重訊號 + 判定三重編碼 + ▼); design.md §"Approach" a11y components; test-cases TC-R25-1, TC-R25-2 (register RED) referencing master TC-039. Author: test-engineer. Renders the component to static HTML; runs axe headless + DOM assertions.</context>
  <steps>1. Register TC-R25-1..2 (Status RED). 2. Render diff.html with a fixture diff; assert `<ins>`/`<del>` semantics + per-line +/− text prefix + a non-color icon per change; assert unified mode is the AT/narrow default and a "next change" control with a keyboard shortcut exists. 3. Render verdict.html; assert each verdict cell carries text PASS/FAIL + icon + color, and a regression shows the numeric value + ▼ marker (not red alone). 4. Run axe headless; assert zero color-contrast / name-role-value violations. 5. Confirm the suite FAILS for the right reason (components absent); paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_diff_verdict_a11y.py -q</verify>
  <done>TC-R25-1..2 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(a11y): RED diff + verdict triple-encoding (M5-T07r)`.</done>
</task>

<task id="M5-T07" status="pending" files="src/litmus/web/templates/components/diff.html NEW, src/litmus/web/templates/components/verdict.html NEW, src/litmus/web/static/css/a11y.css NEW, src/litmus/web/static/js/diff-nav.js NEW, tests/a11y/test_diff_verdict_a11y.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the diff component (semantic ins/del + prefix + shading + icon, dual mode, jump-to-next-change) and the triple-encoded verdict component (text+icon+color, regression value+▼) so add/del and PASS/FAIL are perceivable without color (R25).</objective>
  <context>R25; spec §8.7 diff + verdict encoding; design.md §"Approach" web/ a11y components; makes TC-R25-1..2 GREEN. Components are Jinja macros reused across all four pages + label form.</context>
  <steps>1. diff.html: `<ins>/<del>` semantic markup, per-line +/− text prefix, shading class + icon glyph per change; side-by-side and unified modes, unified as AT/narrow default. 2. diff-nav.js: "jump to next change" keyboard shortcut + focus move (progressive-enhancement, degrades to anchor links). 3. verdict.html: text PASS/FAIL + icon + color; regression cell shows numeric value + ▼. 4. a11y.css: non-color shading + focus-visible styles meeting WCAG 2.2 AA contrast. 5. Make M5-T07r green; ruff/format clean.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_diff_verdict_a11y.py -q</verify>
  <done>TC-R25-1..2 GREEN; diff + verdict encode without color-only, jump-to-next-change works; append this verify line to plan/verified.list; commit `feat(a11y): diff + verdict triple-encoding components (M5-T07)`.</done>
</task>

<task id="M5-T08r" status="pending" files="tests/a11y/test_live_prg_a11y.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing test proves async completion announces via aria-live=polite, approval-class actions are full-page PRG with defined focus landing, and no enable condition depends on scroll/dwell.</objective>
  <context>R25; spec §8.7 (通告事件表 aria-live=polite; 簽核類動作全頁 PRG; 不得繫於捲動/停留); design.md §"Approach" BC3 full-page PRG + polling; test-cases TC-R25-3, TC-R25-4 (register RED) referencing master TC-038. Author: test-engineer. Renders fragments to static HTML + DOM/axe assertions.</context>
  <steps>1. Register TC-R25-3..4 (Status RED). 2. Render the status region; assert an `aria-live="polite"` region exists for run-complete / approval-arrived / guard-met announcements. 3. Assert each htmx swap declares a focus-landing target. 4. Render an approval-class form; assert it submits as full-page PRG (POST→redirect→GET), not an in-place swap. 5. Assert no submit/enable control is gated on scroll position or a dwell timer. 6. Confirm the suite FAILS for the right reason; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_live_prg_a11y.py -q</verify>
  <done>TC-R25-3..4 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(a11y): RED aria-live + PRG + no scroll-gating (M5-T08r)`.</done>
</task>

<task id="M5-T08" status="pending" files="src/litmus/web/templates/components/live_region.html NEW, src/litmus/web/templates/components/prg_form.html NEW, src/litmus/web/static/js/focus-landing.js NEW, tests/a11y/test_live_prg_a11y.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the aria-live=polite status region, the full-page PRG approval-form macro, and per-swap focus-landing so async completion is announced and approval actions never depend on scroll/dwell (R25).</objective>
  <context>R25; spec §8.7 dynamic-interaction a11y; design.md §"Approach" BC3 (full-page PRG, polling not SSE); makes TC-R25-3..4 GREEN. Layers onto the four pages + label form via shared macros.</context>
  <steps>1. live_region.html: `aria-live="polite"` status region macro fed by run-complete / approval-arrived / guard-met events. 2. prg_form.html: approval-class form macro that POSTs then redirects (PRG) with anti-double-submit + native focus/history. 3. focus-landing.js: define a focus-landing target for each htmx swap (progressive enhancement). 4. Ensure no enable condition reads scroll position or dwell time. 5. Make M5-T08r green; ruff/format clean.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_live_prg_a11y.py -q</verify>
  <done>TC-R25-3..4 GREEN; aria-live announces async completion, approval actions full-page PRG, no scroll/dwell gating; append this verify line to plan/verified.list; commit `feat(a11y): aria-live + PRG + focus-landing components (M5-T08)`.</done>
</task>
