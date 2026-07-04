# Plan M5-06: litmus-impl-plan — feature docs completion (F1–F8 + CLI ref + API contract + a11y contract)
Budget: ~11k ≤ 50% usable ctx (32K) | Tasks: 3 docs (no RED — no behavioral scenario) | Wave: 1
Depends on: M1–M5 implementation (docs describe shipped behavior). This file = plan-06 (final) of the M5 plan-NN set.
Milestone task-ID range: M5-T01…M5-T39. This file consumes M5-T11…M5-T13 (no RED suffixes — docs carry a lint/link-check verify, not a RED test per forge-plan-tasks: pure documentation, no runnable behavioral scenario).
Requirements (this file): none owned — this satisfies design.md deliverable inventory item 5 (feature docs: F1–F8 + CLI ref §8.2 + UX API contract §8.6 + a11y contract §8.7).

## Verify (machine oracle, docs)
Markdown lint + link validity via `pymarkdown` (uv-installable, non-interactive, idempotent). Each task lints the exact files it creates; broken relative links / malformed markdown fail the scan. All three tasks append their scan line to `plan/verified.list`.

## Task order (topological; wave=1)
1. M5-T11: F1–F4 capability docs (enforcement + governance capabilities).
2. M5-T12: F5–F8 capability docs (gate + replay + cross-model + audit).
3. M5-T13: reference docs (CLI ref, UX API contract, a11y contract).
All three are independent; ordered by convention (wave=1). All marked skippable=true — docs are non-pipeline-blocking (no downstream task consumes them); on failure the lane continues and docs are re-attempted, they never gate build oracles.

<task id="M5-T11" status="pending" files="docs/features/F1-five-piece-standard.md NEW, docs/features/F2-lifecycle-state-machine.md NEW, docs/features/F3-golden-set-governance.md NEW, docs/features/F4-judge-instrumentation.md NEW" test-first="false" budget="~3.5k" skippable="true">
  <objective>Author capability docs F1–F4 (five-piece standard, lifecycle state machine, golden-set governance, judge instrumentation) from source spec §1.2, each linking to its requirements + CLI verbs.</objective>
  <context>design.md deliverable item 5; source spec §1.2 F1–F4 (titles verbatim), §2 RACI, §4.1 lifecycle, §8.5 golden set, §5.2 judge; spec-delta R1/R2/R7–R12/R24. No behavioral scenario — documentation of shipped behavior.</context>
  <steps>1. F1-five-piece-standard.md: Policy→Spec→Rubric→GoldenSet→Gate, AI-drafts/human-finalizes (R7), RACI reference. 2. F2-lifecycle-state-machine.md: the §4.1 graph + system-computed guards + skip-impossible (R2). 3. F3-golden-set-governance.md: κ≥0.8 blind dual annotation + provenance + synthetic cap + contamination (R8–R10, R24). 4. F4-judge-instrumentation.md: calibrate-before-scoring + version pin + temp lock (R11, R12). 5. Each doc: capability summary, requirement ids, CLI verbs, relative links to reference docs (M5-T13). 6. Run the lint/link scan clean.</steps>
  <verify>cd litmus && uv run pymarkdown scan docs/features/F1-five-piece-standard.md docs/features/F2-lifecycle-state-machine.md docs/features/F3-golden-set-governance.md docs/features/F4-judge-instrumentation.md</verify>
  <done>F1–F4 docs present + lint/link-clean; append this verify line to plan/verified.list; commit `docs(features): F1–F4 capability docs (M5-T11)`.</done>
</task>

<task id="M5-T12" status="pending" files="docs/features/F5-regression-gate.md NEW, docs/features/F6-historical-replay.md NEW, docs/features/F7-cross-model-measurement.md NEW, docs/features/F8-audit-chain.md NEW" test-first="false" budget="~3.5k" skippable="true">
  <objective>Author capability docs F5–F8 (regression gate, historical replay, cross-model measurement, audit chain) from source spec §1.2, each linking to its requirements + CLI verbs.</objective>
  <context>design.md deliverable item 5; source spec §1.2 F5–F8 (titles verbatim), §5.1/§5.2 gate + stats, §5.3 replay, §5.4 audit; spec-delta R3/R4/R13–R18/R20. Documentation of shipped behavior.</context>
  <steps>1. F5-regression-gate.md: trigger matrix + full regression + paired difference + non_negotiable terminal (R3, R4, R13–R16). 2. F6-historical-replay.md: N-day backtest, flip report, publish-gating (R17). 3. F7-cross-model-measurement.md: quality/cost/latency table + paired conclusion (R18). 4. F8-audit-chain.md: seven-element append-only SHA-256 chain + standalone export (R20). 5. Each doc: summary, requirement ids, CLI verbs, relative links to reference docs. 6. Run the lint/link scan clean.</steps>
  <verify>cd litmus && uv run pymarkdown scan docs/features/F5-regression-gate.md docs/features/F6-historical-replay.md docs/features/F7-cross-model-measurement.md docs/features/F8-audit-chain.md</verify>
  <done>F5–F8 docs present + lint/link-clean; append this verify line to plan/verified.list; commit `docs(features): F5–F8 capability docs (M5-T12)`.</done>
</task>

<task id="M5-T13" status="pending" files="docs/reference/cli-reference.md NEW, docs/reference/api-contract.md NEW, docs/reference/a11y-contract.md NEW" test-first="false" budget="~4k" skippable="true">
  <objective>Author the reference docs: CLI command reference (§8.2), UX API contract (§8.6), and a11y contract (§8.7), matching the shipped verbs / payloads / WCAG requirements.</objective>
  <context>design.md deliverable item 5; source spec §8.2 CLI verbs, §8.6 API contract shapes, §8.7 a11y contract; design.md §"CLI command map" + §"API surface"; spec-delta R21 (CLI/Web same payload), R25 (WCAG 2.2 AA + APG). Documentation of shipped surface.</context>
  <steps>1. cli-reference.md: every `litmus` verb (std/dataset/judge/run/change/replay/baseline/audit) with args + the same-payload note (R21). 2. api-contract.md: approve `{id,version_token,receipts[],attestation}` + 422/409 shapes, receipt endpoint, run-progress payload, list params, cross-fingerprint refusal (§8.6). 3. a11y-contract.md: WCAG 2.2 AA + APG requirements — diff triple-signal, verdict triple-encode+▼, aria-live=polite, full-page PRG, no scroll/dwell gating, DoD 6/7 acceptance (§8.7). 4. Cross-link from F1–F8 docs (M5-T11/T12). 5. Run the lint/link scan clean.</steps>
  <verify>cd litmus && uv run pymarkdown scan docs/reference/cli-reference.md docs/reference/api-contract.md docs/reference/a11y-contract.md</verify>
  <done>CLI ref + API contract + a11y contract docs present + lint/link-clean; append this verify line to plan/verified.list; commit `docs(reference): CLI + API contract + a11y contract (M5-T13)`.</done>
</task>
