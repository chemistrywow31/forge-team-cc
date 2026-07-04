# Plan M5-05: litmus-impl-plan — acceptance drills (DoD 6/7) + BC6 precondition + acceptance-env smoke
Budget: ~14k ≤ 50% usable ctx (32K) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M5-T07/T08 (a11y components applied to all four pages + label form), M4f (inbox write surface + email deep-link event), M1 config. This file = plan-05 of the M5 plan-NN set. Homes the M5 script-final per roadmap §6 ("any deployment-precondition script whose subject completes here"): `scripts/acceptance-env.sh` + the BC6 email deep-link env precondition.
Milestone task-ID range: M5-T01…M5-T39. This file consumes M5-T09…M5-T10 (+ RED suffixes).
Requirements/DoD (this file): R25 → DoD 6 (U6 keyboard-only approval), DoD 7 (U7 screen-reader walkthrough); BC6 (email deep-link deployment precondition).

## Verify types
- **Machine oracle** (enters verified.list): page-level axe/pa11y acceptance suite across the four governance pages + label form (keyboard-trap, name-role-value, contrast, landmark rules) via `axe-playwright-python` under pytest; acceptance-env smoke via pytest.
- **Drill-type verify** (human-executed at UAT, documented in uat.md — NEVER enters verified.list): the keyboard-only walkthrough (U6) and screen-reader walkthrough (U7). The plan machine-gates what is automatable and hands the residual human walkthrough to the UAT gate (TC-038/039 are drill cases; TC-045/046 are their UAT rows).

## R → task → TC map
- R25 / DoD 6+7 → M5-T09 (`tests/a11y/test_acceptance_pages.py`, `docs/acceptance/dod6-keyboard-drill.md`, `docs/acceptance/dod7-screenreader-drill.md`) → TC-R25-5 (page-level axe: four pages + label form pass keyboard-trap + name-role-value + contrast, no color-only); drill rows TC-038 (U6), TC-039 (U7). Also records the §10 receipt-ritualization check in the drill scripts.
- BC6 → M5-T10 (`scripts/acceptance-env.sh`, `src/litmus/config.py`, `tests/e2e/test_acceptance_env_smoke.py`) → TC-M5-ENV-1 (acceptance-env bootstrap smoke passes; config refuses to start without the BC6 email deep-link env).

## Task order (topological; wave=1)
1. M5-T09r → M5-T09: the page-level acceptance suite + drill scripts gate the assembled a11y work; build first.
2. M5-T10r → M5-T10: the acceptance-env + BC6 precondition provides the environment the drills run in; depends on the pages existing.

Note (RED/verified.list): per dispatch, RED verifies are NEVER appended to `plan/verified.list`; only the GREEN impl task appends its (machine) verify line. Drill-type verifies never enter verified.list.

<task id="M5-T09r" status="pending" files="tests/a11y/test_acceptance_pages.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing page-level axe suite proves the four governance pages + label form are keyboard-operable and perceivable without color before the acceptance harness + drill scripts exist.</objective>
  <context>R25, DoD 6/7; spec §8.7 + §9.6 DoD 6-7 + §10 (receipt ritualization); design.md §"Affected components" four-page UI + label form; test-cases TC-R25-5 (register RED), drill rows TC-038/039. Author: test-engineer. Renders each page to static HTML; runs axe headless (keyboard-trap, name-role-value, contrast, landmark rules).</context>
  <steps>1. Register TC-R25-5 (Status RED); confirm drill rows TC-038/039 reference uat.md U6/U7. 2. For each of the four pages (overview, run report, replay report, inbox) + label form, render and run axe headless. 3. Assert zero violations of keyboard-trap, name-role-value, color-contrast, and landmark rules. 4. Assert every interactive control is reachable/operable via keyboard attributes (tabindex/role, no mouse-only handlers). 5. Confirm the suite FAILS for the right reason (harness absent); paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_acceptance_pages.py -q</verify>
  <done>TC-R25-5 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(a11y): RED page-level acceptance axe suite (M5-T09r)`.</done>
</task>

<task id="M5-T09" status="pending" files="tests/a11y/test_acceptance_pages.py, docs/acceptance/dod6-keyboard-drill.md NEW, docs/acceptance/dod7-screenreader-drill.md NEW" test-first="true" budget="~5k" skippable="false">
  <objective>Green the page-level axe acceptance suite across the four pages + label form and author the DoD 6 (keyboard-only) and DoD 7 (screen-reader) human drill scripts + receipt-ritualization check for the UAT gate.</objective>
  <context>R25, DoD 6/7; spec §8.7 + §9.6 + §10; design.md four-page UI; makes TC-R25-5 GREEN; drills TC-038/039 remain human (uat U6/U7). The machine suite fixes any residual page-level a11y gaps the components (M5-T07/08) did not cover.</context>
  <steps>1. Make the page-level axe suite pass for all four pages + label form (patch page templates for any residual landmark/label gaps). 2. dod6-keyboard-drill.md: step-by-step inbox→evidence→attestation→approve/return keyboard-only script with expected focus order + a pass/fail checklist, cross-linked from uat U6. 3. dod7-screenreader-drill.md: four-page + label-form screen-reader walkthrough script asserting diff add/del, verdicts, guard status, async announcements perceivable without color, cross-linked from uat U7. 4. Add the §10 receipt-ritualization check step (attestation is content-quiz, not one-click) to the drill scripts. 5. Confirm the machine suite is GREEN; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/a11y/test_acceptance_pages.py -q</verify>
  <done>TC-R25-5 GREEN; DoD 6/7 human drill scripts written + linked to uat U6/U7 (drill-type verify, human-executed at UAT, NOT in verified.list); append this machine verify line to plan/verified.list; commit `feat(a11y): page-level acceptance suite + DoD 6/7 drill scripts (M5-T09)`.</done>
</task>

<task id="M5-T10r" status="pending" files="tests/e2e/test_acceptance_env_smoke.py NEW" test-first="true" budget="~2k" skippable="false">
  <objective>RED: failing smoke test proves acceptance-env bootstrap brings up the stack and that config refuses to start without the BC6 email deep-link env before the script + precondition exist.</objective>
  <context>BC6 (email deep-link is a deployment precondition, not optional); spec §8.3 + §12 D-4; design.md §"Proposed source tree" scripts/ + config.py; roadmap §6 script-final homing; test-cases TC-M5-ENV-1 (register RED). Author: test-engineer. Runs the bootstrap in a `--check` (idempotent, no real services) mode + asserts a config validation error when the email deep-link env is unset.</context>
  <steps>1. Register TC-M5-ENV-1 (Status RED). 2. Assert `scripts/acceptance-env.sh --check` exits 0 and reports the required env schema (idempotent, no state mutation). 3. Assert `config.py` raises a clear startup error when the BC6 email-deep-link base-URL env is missing. 4. Assert the same config loads cleanly when the env is present. 5. Confirm the suite FAILS for the right reason (script/precondition absent); paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/e2e/test_acceptance_env_smoke.py -q</verify>
  <done>TC-M5-ENV-1 registered RED and failing for the right reason; RED verify NOT appended to verified.list; commit `test(ops): RED acceptance-env smoke + BC6 precondition (M5-T10r)`.</done>
</task>

<task id="M5-T10" status="pending" files="scripts/acceptance-env.sh NEW, src/litmus/config.py, tests/e2e/test_acceptance_env_smoke.py" test-first="true" budget="~5k" skippable="false">
  <objective>Finalize the acceptance-env full-stack bootstrap script and enforce the BC6 email deep-link env as a hard startup precondition so the acceptance drills run in a correctly-configured stack.</objective>
  <context>BC6; spec §8.3 + §12 D-4; design.md §"Approach" single-VM + Docker Compose + roadmap §6 (M5 finalizes the deployment-precondition script whose subject completes here); makes TC-M5-ENV-1 GREEN.</context>
  <steps>1. acceptance-env.sh: bootstrap api+worker+pg (compose up) + migrate + seed the synthetic worked-example standard; support an idempotent `--check` mode that validates config/env without mutating state. 2. config.py: require the BC6 email deep-link base-URL env; raise a clear error at startup if absent. 3. Wire the acceptance-env into the smoke test path used by the DoD 6/7 drills. 4. Keep the smoke test idempotent (ephemeral/`--check`, teardown inside the test). 5. Make M5-T10r green; ruff clean.</steps>
  <verify>cd litmus && uv run pytest tests/e2e/test_acceptance_env_smoke.py -q && uv run ruff check src/litmus/config.py</verify>
  <done>TC-M5-ENV-1 GREEN; acceptance-env bootstrap smoke passes + BC6 email deep-link enforced as startup precondition; append this verify line to plan/verified.list; commit `feat(ops): acceptance-env bootstrap + BC6 email precondition (M5-T10)`.</done>
</task>
