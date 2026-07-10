# Plan m3-goldenset-judge: litmus-impl-plan — M3 golden-set schema + judge calibration foundation
Budget: ~16k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED (4 blocks) | Wave: 1
Depends on: M2 exit (runner + judge_config fingerprint + baseline ledger; roadmap §M2 interface)
Milestone: M3 (W5–6) | Task-ID range: M3-T01…M3-T39 (roadmap §3) | this file uses M3-T01, M3-T02

## Requirements owned by M3 (roadmap §4) and where each lands
M3 owns **R7, R8, R9, R10, R11, R12, R24**. This is the §8.5 地基工序 — NON-DEFERRABLE, must
precede M4 (roadmap §2). The full allocation exceeds one budget-legal plan file (2 impl + 2 RED
≈ 16k = the EC-5 50% cap), so M3 is split across sibling plans. This file covers the schema +
judge foundation; the rest are enumerated in §"Deferred to sibling M3 plans" and MUST be authored
before M4 build starts.

| R | Scenario (spec-delta) | Task (this file) | TC (test-cases.md, RED-first) |
|---|-----------------------|------------------|-------------------------------|
| R9  | provenance NOT NULL ∈{production,expert,synthetic}; synthetic ≤40% cap; 41% rejected | M3-T01 | TC-M3-01, TC-M3-02 |
| R7 (ground_truth arm) | golden_item ground_truth writer is a human SME account, never AI/service | M3-T01 | TC-M3-03 |
| R11 | uncalibrated JudgeConfig refuses scoring; prompt/param change forces recalibration; version pinned | M3-T02 | TC-M3-04, TC-M3-05 |
| R12 | judge temperature outside 0–0.1 refused/clamped | M3-T02 | TC-M3-06 |

R7 (state-machine self-advance arm), R8, R10, R24 → sibling M3 plans (§"Deferred", below).

## Task order (topological, wave=1 — one agent at a time)
1. **M3-T01r → M3-T01** — golden-set schema is the foundation every other M3 task reads; build first.
2. **M3-T02r → M3-T02** — judge calibration gate; independent of golden schema but serialized (wave=1).
Both blocking (skippable=false): §8.5 foundation, no M4 regression Run can score without them.

## Verify discipline (progress-management §2)
Every impl `<verify>` is non-interactive, repo-root-relative (`cd litmus && …`), idempotent (tests
build schema via an ephemeral / transaction-rolled-back DB fixture — never the one-shot alembic
migration script — so re-runs mutate nothing). RED `<verify>` proves the gap (non-zero pytest →
`test $? -ne 0` returns 0) and is **NOT** appended to `verified.list`; only the impl task's verify
line is appended, in the impl's atomic commit.

<task id="M3-T01r" status="pending" files="tests/unit/test_golden_schema.py NEW, tests/unit/test_provenance.py NEW" test-first="true" budget="~2.5k" skippable="false">
  <objective>RED unit tests that fail (for absence of golden schema + provenance module) proving provenance is mandatory, synthetic is capped at 40%, and ground_truth accepts only a human writer.</objective>
  <context>R9, R7 (ground_truth arm); design.md §"Data model" (golden_set/golden_item); test-cases TC-M3-01/02/03. Author by test-engineer, forge-test-cases + forge-tdd.</context>
  <steps>1. test_golden_schema.py: inserting a golden_item with provenance NULL raises an integrity error (via ephemeral DB fixture). 2. test_provenance.py: a set already at 40% synthetic rejects a 41st synthetic item citing the ≤40% cap. 3. test_provenance.py: setting ground_truth via an AI/service account is rejected; via a human SME account it is accepted. 4. Register TC-M3-01/02/03 as RED rows in test-cases.md. 5. Run to confirm each fails for the right reason (import/attribute error or missing constraint), not a typo.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_golden_schema.py tests/unit/test_provenance.py -q; test $? -ne 0</verify>
  <done>3 tests RED for the stated reason; TC-M3-01/02/03 rows added RED to test-cases.md; do NOT append to verified.list; commit `test(golden): RED provenance+cap+human-groundtruth (M3-T01r)`.</done>
</task>

<task id="M3-T01" status="pending" files="src/litmus/db/models.py, src/litmus/db/migrations/versions/m3a_golden_set.py NEW, src/litmus/golden/__init__.py NEW, src/litmus/golden/provenance.py NEW, src/litmus/api/schemas/golden.py NEW" test-first="true" budget="~5.5k" skippable="false">
  <objective>Add golden_set/golden_item schema with provenance NOT NULL enum, enforce the synthetic ≤40% cap and human-only ground_truth writer, turning M3-T01r GREEN.</objective>
  <context>R9, R7 (ground_truth arm); design.md §"Data model — DDL sketch" (golden_set(version), golden_item(provenance ENUM NOT NULL, ground_truth, labels JSONB, kappa)), §"API surface"; roadmap M3; TC-M3-01/02/03.</context>
  <steps>1. models.py: add golden_set(version) and golden_item(provenance ENUM(production,expert,synthetic) NOT NULL, ground_truth, ground_truth_author_kind, labels JSONB, kappa). 2. Alembic migration m3a_golden_set.py creating both tables incl. the provenance NOT NULL enum. 3. provenance.py: enforce_synthetic_cap(set_id, cap=0.40) rejecting an add that would exceed the cap; set_ground_truth(item, author) rejecting a non-human (AI/service) author. 4. schemas/golden.py: pydantic request/response shapes (same payload for CLI+Web, R21). 5. Run M3-T01r tests → GREEN. 6. Append this task's verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_golden_schema.py tests/unit/test_provenance.py -q && uv run ruff check src/litmus/golden src/litmus/db/models.py && uv run mypy src/litmus/golden</verify>
  <done>R9 + R7 (ground_truth) scenarios pass; verify line appended to plan/verified.list; commit `feat(golden): provenance NOT NULL + synthetic cap + human ground_truth (M3-T01)`.</done>
</task>

<task id="M3-T02r" status="pending" files="tests/unit/test_judge_calibration.py NEW, tests/unit/test_judge_temperature.py NEW" test-first="true" budget="~2.5k" skippable="false">
  <objective>RED unit tests that fail (for absence of the calibration gate) proving an uncalibrated or changed JudgeConfig refuses scoring and temperature outside 0–0.1 is refused.</objective>
  <context>R11, R12; design.md §"Data model" (judge_config UNIQUE fingerprint from M2, judge_calibration), §"API surface"; test-cases TC-M3-04/05/06. Author by test-engineer.</context>
  <steps>1. test_judge_calibration.py: requesting a scoring Run with an uncalibrated JudgeConfig is refused. 2. test_judge_calibration.py: a calibrated judge whose prompt changes (new fingerprint) is refused until a fresh calibration meets the P/R threshold. 3. test_judge_temperature.py: a judge invocation at temp=0.5 is refused; temp=0.05 is accepted. 4. Register TC-M3-04/05/06 RED in test-cases.md. 5. Run to confirm RED for the right reason.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_judge_calibration.py tests/unit/test_judge_temperature.py -q; test $? -ne 0</verify>
  <done>3 tests RED for the stated reason; TC-M3-04/05/06 added RED to test-cases.md; do NOT append to verified.list; commit `test(judge): RED calibration gate + temp lock (M3-T02r)`.</done>
</task>

<task id="M3-T02" status="pending" files="src/litmus/judge/__init__.py NEW, src/litmus/judge/calibration.py NEW, src/litmus/db/models.py, src/litmus/db/migrations/versions/m3b_judge_calibration.py NEW, src/litmus/api/schemas/judge.py NEW" test-first="true" budget="~5.5k" skippable="false">
  <objective>Block scoring until a JudgeConfig calibration meets the P/R threshold, pin the judge version and force recalibration on fingerprint change, and lock judge temperature to 0–0.1, turning M3-T02r GREEN.</objective>
  <context>R11, R12; design.md §"Data model" (judge_calibration precision/recall/passed; judge_config UNIQUE fingerprint), §"API surface", §"CLI command map" (judge calibrate); roadmap M3; TC-M3-04/05/06. Consumes the M2 fingerprint function (roadmap §M2 interface).</context>
  <steps>1. models.py: add judge_calibration(judge_fingerprint, precision, recall, passed bool). 2. migration m3b_judge_calibration.py. 3. calibration.py: assert_scorable(judge_fingerprint) refuses when no passing calibration exists for the current fingerprint (change of model/prompt/param → new fingerprint → refused). 4. calibration.py: assert_temperature(t) refuses t outside [0.0, 0.1]. 5. schemas/judge.py: calibration report + refusal payload shapes. 6. Run M3-T02r → GREEN; append verify line to plan/verified.list in the same commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_judge_calibration.py tests/unit/test_judge_temperature.py -q && uv run ruff check src/litmus/judge && uv run mypy src/litmus/judge</verify>
  <done>R11 + R12 scenarios pass; verify line appended to plan/verified.list; commit `feat(judge): calibration gate + version pin + temperature lock (M3-T02)`.</done>
</task>

## Deferred to sibling M3 plans (author BEFORE M4 build; roadmap §2 non-deferrable)
Budget forces these out of this file (each file ≤ 2 impl + 2 RED ≈ 16k). Each remains an M3 task
(range M3-T03…M3-T39), RED-paired, verify-gated. Recommended sibling plan files:

| Sibling plan | R | Scope (design.md / spec §) | Est. tasks |
|--------------|---|----------------------------|-----------|
| m3-contamination.md | R10 | `golden/contamination.py` — embedding similarity + memorization probe screens new items before admission; near-dup flagged, not silently admitted (spec §5.1) | 1 impl + 1 RED |
| m3-kappa-promote.md | R8 | `golden/kappa.py` (κ at batch boundary only), silver→gold promotion guard (κ≥0.8), **server-controlled blind dual annotation dispatch** (spec §8.5, F3) | 2 impl + 2 RED |
| m3-standard-sm.md | R7 (SM arm) | `statemachine/standard_version_sm.py` actor/role guard: AI draft cannot self-advance past `in_review` without a human Owner (spec §4.1, F1) | 1 impl + 1 RED |
| m3-labelform.md (+ -02) | R24 | `web/` SSR label form: signed capability-URL access (no CLI/SSO for SMEs), pre-submit edit then append-only, disagreement queue (κ-failing dims first) after batch close (spec §8.5) — stack-vanilla-web + a11y (R25 lands M5) | 2–3 impl + RED each |
| m3-seed-synthetic.md | (Q2) | `scripts/seed-synthetic-standard.py` synthetic worked-example standard (machinery + test fixture; real first standard is an owner build-time input) + finalize `scripts/dev-bootstrap.sh` (roadmap §6) | 1 impl + 1 RED |

## M3 exit (roadmap §2) — provable only after ALL sibling plans land
κ<0.8 blocks silver→gold with server-side blindness (R8); 41% synthetic rejected (R9); near-dup
flagged (R10); uncalibrated/changed judge refuses scoring (R11); temp 0.5 refused (R12); AI draft
cannot self-advance past in_review + ground_truth human-only (R7); label form append-only +
disagreement queue (R24). This file delivers R9, R11, R12, R7(ground_truth arm).
