# Plan M5-01: litmus-impl-plan — audit hash-chain + export (R20 / DoD 5)
Budget: ~15.5k ≤ 50% usable ctx (32K) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4 exit (event stream — M5 registers `replay ready`; audit records reference M4 action stream) | Requirements (this file): R20
Milestone-owned R (roadmap §4): R17, R20, R25 | Milestone-owned DoD (roadmap §5): DoD 4, DoD 5, DoD 6, DoD 7
Milestone task-ID range: M5-T01…M5-T39 (roadmap §3). This file consumes M5-T01…M5-T02 (+ RED suffixes).

## M5 decomposition map (this file = first of the milestone's plan-NN set — see CONCERNS)
This 50%-budget file authors the audit-chain core only. The remaining M5 scope exceeds one budget
file (forge-plan-tasks 2–3-task rule + EC-5 + progress-management §5 "overflow → new plan file") and
must be authored as M5 plan-02…plan-06 under the same ID range:
- plan-02  M5-T03…M5-T04  replay/backtest.py — 30-day flip report + publish-gating (R17, DoD 4, U5)
- plan-03  M5-T05…M5-T07  web/ standard-overview page (guard-checks list §8.4) + audit tab (sampling-audit / zero-touch-approval-rate §8.4/§10) + replay-report page (direction-split first screen §8.4)
- plan-04  M5-T08…M5-T12  a11y acceptance components: diff `<ins>/<del>`+prefix+icon (§8.7), triple-encoded verdicts (text+icon+color, ▼), `aria-live=polite` async announce, full-page PRG on approval-class actions, no scroll/dwell gating — each with a pa11y/axe machine oracle (R25)
- plan-05  M5-T13…M5-T16  acceptance drill: keyboard-only approval walkthrough (DoD 6, U6, human script + axe keyboard-trap oracle); screen-reader four-page+label-form walkthrough (DoD 7, U7, human script); receipt-ritualization check (§10); deployment-precondition finalization (BC6 email-deep-link env + `scripts/acceptance-env.sh` full-stack bootstrap smoke — see CONCERNS on roadmap §6)
- plan-06  M5-T17…M5-T20  feature docs completion: F1–F8 capability docs + CLI ref (§8.2) + UX API contract doc (§8.6) + a11y contract doc (§8.7), each with a docs link-check/lint verify
R/DoD coverage in THIS file: R20 → M5-T01, M5-T02; DoD 5 → M5-T02 (U3). R17/R25 + DoD 4/6/7 are homed
in plan-02…plan-05 above (per progress-management §3 the milestone's owned-R coverage completes across
its full plan-NN set, not within one file).

## Task order (topological; wave=1)
1. M5-T01r → M5-T01: hashchain is the primitive every governance/Run record links into — first.
2. M5-T02r → M5-T02: export + standalone verifier consume the chain M5-T01 produces — second.

<task id="M5-T01r" status="pending" files="tests/unit/test_hashchain.py NEW" test-first="true" budget="~2.5k">
  <objective>RED: failing unit tests prove the seven-element append-only SHA-256 chain and tamper detection before hashchain.py exists.</objective>
  <context>R20; design.md §"Data model" audit_record + §"CLI"; source spec §5.4/§1.2 F8; register TC-R20-1 (seven-element record shape), TC-R20-2 (this_hash = SHA256(prev_hash || canonical(payload)) links seq n→n+1), TC-R20-3 (mutating any element of record k breaks verification at exactly seq k) in test-cases.md.</context>
  <steps>1. Create test-cases.md rows TC-R20-1..3 (Status RED). 2. Write test_hashchain.py asserting a built record has exactly the seven §5.4 elements (seq, prev_hash, this_hash, payload, separation_of_duties, sampling_audit, action-envelope). 3. Assert genesis record prev_hash is the fixed zero-seed and this_hash recomputes deterministically. 4. Assert appending N records yields a chain where each this_hash feeds the next prev_hash. 5. Assert a verify() over a hand-tampered record returns failure naming the tampered seq. 6. Confirm the suite FAILS (import/attr error) for the right reason; paste failure tail in the commit.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_hashchain.py -q</verify>
  <done>TC-R20-1..3 registered RED and failing for the right reason; append verify to plan/verified.list; commit `test(audit): RED seven-element hash-chain + tamper detection (M5-T01r)`</done>
</task>

<task id="M5-T01" status="pending" files="src/litmus/audit/hashchain.py NEW" test-first="true" budget="~5k">
  <objective>Implement the append-only seven-element SHA-256 hash-chain so every governance action / Run appends a prev-linked record and verify() localizes any tampering to its seq.</objective>
  <context>R20; design.md §"Data model" audit_record (append-only, no UPDATE/DELETE grant) + §Approach; source spec §5.4/§1.2 F8; makes TC-R20-1..3 GREEN.</context>
  <steps>1. Define the seven-element record builder (seq, prev_hash, this_hash, payload, separation_of_duties, sampling_audit, action-envelope) with a canonical JSON serialization for hashing. 2. Compute this_hash = SHA256(prev_hash || canonical(payload)); genesis prev_hash = fixed zero-seed. 3. Provide append(prev_record, payload, sod, sampling) returning the next record. 4. Provide verify(records[]) → (ok, first_bad_seq) that recomputes the chain and localizes the break. 5. Keep the module pure (no DB) so the Stop-gate re-run is idempotent; DB persistence to audit_record is exercised in M5-T02 integration. 6. Run pytest + ruff to confirm GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/unit/test_hashchain.py -q && uv run ruff check src/litmus/audit/hashchain.py</verify>
  <done>TC-R20-1..3 GREEN; append-only chain + seq-localized verify pass; append verify to plan/verified.list; commit `feat(audit): seven-element append-only SHA-256 hash-chain (M5-T01)`</done>
</task>

<task id="M5-T02r" status="pending" files="tests/integration/test_audit_export.py NEW" test-first="true" budget="~2.5k">
  <objective>RED: failing integration test proves `litmus audit export` emits a standalone-verifiable bundle that verifies clean and then fails at exactly the tampered link (DoD 5 / U3).</objective>
  <context>R20, DoD 5; design.md §"CLI" (`litmus audit export --range`) + §"API surface"; source spec §8.2/§5.4; UAT U3; register TC-R20-4 (export bundle + standalone verifier passes clean) and TC-R20-5 (altering one exported record → verifier fails at that link) in test-cases.md.</context>
  <steps>1. Register TC-R20-4..5 (Status RED). 2. Seed an ephemeral DB fixture (create-db + rollback/teardown inside the test — idempotent) with a short audit chain via M5-T01 append. 3. Invoke the export path (CLI/API) to produce a self-contained bundle; run the standalone verifier on it and assert clean PASS. 4. Byte-mutate one record's payload in the exported bundle and re-run the standalone verifier; assert it FAILS naming the exact seq. 5. Assert the verifier needs no live DB/service (reads only the bundle). 6. Confirm the suite FAILS for the right reason (export/verifier absent); paste failure tail in the commit.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_audit_export.py -q</verify>
  <done>TC-R20-4..5 registered RED and failing for the right reason; append verify to plan/verified.list; commit `test(audit): RED standalone-verifiable export + tamper-at-link (M5-T02r)`</done>
</task>

<task id="M5-T02" status="pending" files="src/litmus/audit/export.py NEW, src/litmus/api/routers/audit.py NEW, src/litmus/cli/main.py, tests/e2e/test_audit_verifier_cli.py NEW" test-first="true" budget="~5.5k">
  <objective>Implement `litmus audit export --range` + a standalone chain verifier so a third party can verify the SHA-256 chain without the live system and detect any tampered link (DoD 5, U3).</objective>
  <context>R20, DoD 5; design.md §"CLI" + §"API surface" (CLI/Web same payload, R21) + §"Proposed source tree" audit/export.py; source spec §8.2/§5.4; makes TC-R20-4..5 GREEN.</context>
  <steps>1. In export.py build a self-contained bundle (ordered seven-element records + genesis seed + verifier metadata) from audit_record over the requested range. 2. Add a standalone verify entrypoint (runnable with no DB) that recomputes the chain via hashchain.verify() and reports the first bad seq. 3. Wire `GET /audit/export` router consuming the same range params. 4. Map `litmus audit export --range` in cli/main.py to that single-source payload (R21 — no CLI/Web defense gap). 5. Add e2e test invoking the CLI export then the standalone verifier on clean and tampered bundles. 6. Run the full verify to confirm GREEN.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_audit_export.py tests/e2e/test_audit_verifier_cli.py -q && uv run ruff check src/litmus/audit/export.py src/litmus/api/routers/audit.py</verify>
  <done>TC-R20-4..5 GREEN; export bundle verifies clean then fails at the tampered link via the standalone verifier (U3); append verify to plan/verified.list; commit `feat(audit): litmus audit export + standalone chain verifier (M5-T02)`</done>
</task>
