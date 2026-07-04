# Plan M5-03: litmus-impl-plan — standard-overview guard-checks page + audit tab (§8.4 / R20)
Budget: ~15k ≤ 50% usable ctx (32K) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M5-T01/T02 (`audit/hashchain.py` + `audit/export.py` + `api/routers/audit.py`), M1 StandardVersion + guard values (κ, judge P/R, sample n), M4 sampling-audit list. This file = plan-03 of the M5 plan-NN set.
Milestone task-ID range: M5-T01…M5-T39. This file consumes M5-T05…M5-T06 (+ RED suffixes).
Requirements (this file): R20 (audit tab surfaces the chain's sampling-audit view). Overview page is §8.4 UI infrastructure (the third of the four governance pages) — no new owned-R, feeds R25 a11y acceptance in plan-04/05.

## R → task → TC map
- §8.4 overview → M5-T05 (`api/services/guard_checks.py`, `web/templates/standard_overview.html`, `api/routers/standards.py`) → TC-M5-1 (guard-checks list: each guard row = current value / threshold / gap + source link + next-actor; full lifecycle diagram static aria-hidden + text-equivalent; CLI refusal outputs the same guard table — same-source API, R21).
- R20 (audit tab) → M5-T06 (`web/templates/audit_tab.html`, `api/services/audit_view.py`, `api/routers/audit.py`) → TC-R20-6 (audit tab lists sampling-audit entries + zero-touch-approval-rate §8.4/§10; a QA sampling action records back to the hash chain). Master row: TC-037.

## Task order (topological; wave=1)
1. M5-T05r → M5-T05: the guard-checks service + overview page is a standalone read surface; build first.
2. M5-T06r → M5-T06: the audit tab consumes the M5-T01/T02 chain + M4 sampling list; independent of T05 but ordered second by convention (wave=1).

Note (RED/verified.list): per dispatch, RED verifies are NEVER appended to `plan/verified.list`; only the GREEN impl task appends its verify line.

<task id="M5-T05r" status="pending" files="tests/integration/test_standard_overview.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing test proves the standard-overview page renders a guard-checks list (value/threshold/gap/source/next-actor) with the lifecycle diagram as a static aria-hidden legend only.</objective>
  <context>§8.4 (標準總覽=guard checks 清單,非狀態機圖); design.md §"Approach" SSR + §"CLI command map"; test-cases TC-M5-1 (register RED). Author: test-engineer. Deterministic guard-value fixture (κ, judge P/R, sample n), rolled-back DB fixture.</context>
  <steps>1. Register TC-M5-1 (Status RED). 2. Render the overview page for a fixture StandardVersion; assert each guard (κ→label agreement, judge P/R→calibration report, n→labeling progress) is one row with current value, threshold, gap, a source deep-link, and a next-actor. 3. Assert an unmet κ row deep-links to the disagreement queue (§8.5). 4. Assert the full lifecycle diagram is present only as a page-level static legend (`aria-hidden` + text equivalent), never the primary status source. 5. Assert the CLI refusal path emits the same guard table (same-source API). 6. Confirm the suite FAILS for the right reason; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_standard_overview.py -q</verify>
  <done>TC-M5-1 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(web): RED standard-overview guard-checks page (M5-T05r)`.</done>
</task>

<task id="M5-T05" status="pending" files="src/litmus/api/services/guard_checks.py NEW, src/litmus/web/templates/standard_overview.html NEW, src/litmus/api/routers/standards.py, tests/integration/test_standard_overview.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the standard-overview page as a guard-checks list (current value / threshold / gap / source / next-actor), lifecycle diagram as static aria-hidden legend, CLI+Web same-source (R21).</objective>
  <context>§8.4 guard-checks list; design.md §"Approach" SSR + §"API surface" (same payload CLI+Web, R21); makes TC-M5-1 GREEN. Read-only page (R22).</context>
  <steps>1. guard_checks.py: `compute_guard_checks(version)` → ordered rows (κ, judge P/R, sample n, replay-produced) each {value, threshold, gap, source_link, next_actor}. 2. standard_overview.html: render the guard rows; unmet κ deep-links the disagreement queue. 3. Lifecycle diagram embedded as a static legend with `aria-hidden` + a text-equivalent caption (not the status source). 4. routers/standards.py: `GET /standards/{id}/overview` serving the same guard payload the CLI refusal path prints. 5. Make M5-T05r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_standard_overview.py -q && uv run ruff check src/litmus/api/services/guard_checks.py src/litmus/api/routers/standards.py</verify>
  <done>TC-M5-1 GREEN; guard-checks list with values/thresholds/next-actor renders, lifecycle diagram aria-hidden legend only; append this verify line to plan/verified.list; commit `feat(web): standard-overview guard-checks page (M5-T05)`.</done>
</task>

<task id="M5-T06r" status="pending" files="tests/integration/test_audit_tab.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing test proves the audit tab lists sampling-audit entries + zero-touch-approval-rate and that a QA sampling action appends back to the hash chain.</objective>
  <context>R20; spec §8.4 (audit tab) + §10 (sampling / receipt ritualization); design.md §"Data model" audit_record + M4 sampling list; test-cases TC-R20-6 (register RED) referencing master TC-037. Author: test-engineer. Ephemeral DB seeded with a short chain + sampling entries.</context>
  <steps>1. Register TC-R20-6 (Status RED). 2. Seed a chain (M5-T01 append) with sampling-audit entries + some zero-touch approvals. 3. Render the audit tab; assert it lists sampling-audit entries and a computed zero-touch-approval-rate. 4. Perform a QA sampling action (mark an approval sampled/reviewed); assert a new audit record is appended and the chain still verifies clean. 5. Assert QA cannot sample their own approval (§2.3 sampling separation). 6. Confirm the suite FAILS for the right reason; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_audit_tab.py -q</verify>
  <done>TC-R20-6 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(web): RED audit tab + QA sampling action (M5-T06r)`.</done>
</task>

<task id="M5-T06" status="pending" files="src/litmus/web/templates/audit_tab.html NEW, src/litmus/api/services/audit_view.py NEW, src/litmus/api/routers/audit.py, tests/integration/test_audit_tab.py" test-first="true" budget="~5.5k" skippable="false">
  <objective>Implement the audit tab (sampling-audit list + zero-touch-approval-rate) and a QA sampling action that appends to the hash chain, with sampling-self-review refused (R20, §8.4/§10).</objective>
  <context>R20; spec §8.4 audit tab + §10 sampling; design.md §"Data model" audit_record (append-only) + §"Approach"; consumes M5-T01/T02 chain + M4 sampling list; makes TC-R20-6 GREEN.</context>
  <steps>1. audit_view.py: `audit_tab_view(range)` → {sampling_audit_entries, zero_touch_approval_rate, chain_status} + `record_sampling(approval_id, reviewer)` appending a hash-chain record (reuse hashchain.append). 2. Enforce reviewer ≠ approver (§2.3) — refuse self-sampling. 3. audit_tab.html: render the sampling list + zero-touch-rate; each entry deep-links the audited approval. 4. routers/audit.py: add `GET /audit/tab` + `POST /audit/sampling` (single id, same payload CLI+Web). 5. Make M5-T06r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_audit_tab.py -q && uv run ruff check src/litmus/api/services/audit_view.py src/litmus/api/routers/audit.py</verify>
  <done>TC-R20-6 GREEN; audit tab lists sampling-audit + zero-touch-rate, QA sampling appends to chain, self-sampling refused; append this verify line to plan/verified.list; commit `feat(web): audit tab + QA sampling action (M5-T06)`.</done>
</task>
