# Plan M4c: litmus-impl-plan — receipt-guarded ChangeSet approve + dual-sign override
Budget: ~16k ≤ 50% usable ctx (32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: M4b (changeset SM + gate), M2 exit (evidence-receipt machinery POST /evidence/receipts + fingerprint void path)
Requirements: R3 (API/DoD 2: non_negotiable failed → no approve control anywhere), R4 (general degrade → Owner+Reviewer commit-then-reveal dual-sign, trace + sampling), + R6 re-verification at changeset approve (fingerprint change voids receipt, dismisses in-flight approval)
DoD: DoD 2 (U1)

R → task → TC map:
- R3 → M4-T05 (routers/changesets.py approve, services/regression.py) → TC-M4-03c (approve call on non_negotiable-failed ChangeSet → no endpoint/control, hard-blocked), TC-M4-05a (missing receipt/token/attestation → 422 naming it), TC-M4-06 (fingerprint change → receipt void + approval dismissed)
- R4 → M4-T06 (services/dual_sign.py) → TC-M4-04b (commit-then-reveal: 2nd reason captured before 1st revealed), TC-M4-04c (single signer cannot reach approved; override enters audit + sampling list)

Task order (wave=1):
1. M4-T05r → M4-T05: the receipt-guarded approve endpoint (422/409, single-id, no-approve-on-failed, stale-receipt void) — the DoD 2 hard block. Depends on M4b gate.
2. M4-T06r → M4-T06: commit-then-reveal dual-sign override for the `degraded` branch (R4). Depends on M4-T05 (shares the approve endpoint + receipt guard).

Non-negotiables:
- No batch-approve endpoint may exist; approve is single-id. non_negotiable-failed ChangeSet exposes NO
  approve control on any surface (structural, DoD 2 / U1). Missing version_token|receipts[]|attestation → 422
  naming the missing item; actor+time conflict → 409. Fingerprint change → all receipts void + pending
  approval dismissed (R6 re-verified here at the ChangeSet approve boundary).
- Dual-sign is commit-then-reveal: the second signer's independent reason is persisted BEFORE the first
  signer's reason is unlocked; both + the override enter the audit chain and the sampling-audit list.

<task id="M4-T05r" status="pending" files="litmus/tests/integration/test_changeset_approve_guard.py NEW"
      test-first="true" budget="~3k">
  <objective>RED: assert the ChangeSet approve endpoint enforces receipt guard (422 naming), single-id (no batch), no-approve on non_negotiable failed, and stale-receipt void on fingerprint change.</objective>
  <context>R3, R5-guard reuse, R6; spec §4.2 approve guard + §8.3; design.md §"API surface" POST /approvals 422/409; test-cases TC-M4-03c, TC-M4-05a, TC-M4-06. Author: test-engineer. Ephemeral/rolled-back DB fixture.</context>
  <steps>1. Register TC-M4-03c/05a/06 RED. 2. Approve call missing a receipt → 422 naming it; conflicting actor+time → 409. 3. Enumerate routes → assert no endpoint accepts >1 changeset id (no batch). 4. `failed` ChangeSet → approve attempt has no valid transition/control (rejected). 5. Change fingerprint → prior receipt void + pending approval dismissed. 6. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_changeset_approve_guard.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(api): RED changeset approve receipt guard (M4-T05r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T05" status="pending" files="litmus/src/litmus/api/routers/changesets.py, litmus/src/litmus/api/services/regression.py, litmus/src/litmus/api/schemas/changesets.py, litmus/tests/integration/test_changeset_approve_guard.py"
      test-first="true" budget="~6k">
  <objective>Implement the single-id receipt-guarded ChangeSet approve endpoint that hard-blocks non_negotiable failures and voids stale receipts on fingerprint change.</objective>
  <context>R3 (DoD 2), R6; spec §4.2/§8.3; design.md §"API surface"; test-cases TC-M4-03c/05a/06. Reuses M2 receipt-issuance + fingerprint-void machinery.</context>
  <steps>1. `POST /changesets/{id}/approve` `{version_token, receipts[], attestation}` (single id; no batch route). 2. Guard: missing item → 422 naming it; actor+time conflict → 409; `failed` state → reject (no approve path). 3. On fingerprint change hook: void receipts + dismiss pending approval for the ChangeSet. 4. `passed→approved→applied` on valid engineer confirm. 5. Make M4-T05r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_changeset_approve_guard.py -q && uv run ruff check src/litmus/api/routers/changesets.py src/litmus/api/services/regression.py</verify>
  <done>R3 DoD 2 + R6 scenarios pass; TC-M4-03c/05a/06 GREEN; append verify to plan/verified.list; commit `feat(api): receipt-guarded single-id changeset approve, no-override (M4-T05)`.</done>
</task>

<task id="M4-T06r" status="pending" files="litmus/tests/integration/test_dual_sign_override.py NEW"
      test-first="true" budget="~3k">
  <objective>RED: assert general-degrade override needs Owner+Reviewer commit-then-reveal — single signer blocked, 2nd reason captured before 1st revealed, override enters audit + sampling.</objective>
  <context>R4; spec §4.2 + §8.3 (commit-then-reveal); test-cases TC-M4-04b, TC-M4-04c. Author: test-engineer. Ephemeral DB fixture.</context>
  <steps>1. Register TC-M4-04b/04c RED. 2. `degraded` ChangeSet: with only signer 1, assert cannot reach `approved`. 3. Signer 2 submits independent reason; assert signer 1's reason stays locked until signer 2's is persisted, then unlocks (revealed order recorded). 4. Assert override + both reasons appended to audit chain + sampling-audit list. 5. Run; paste failure tail.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_dual_sign_override.py -q</verify>
  <done>Fails for the right reason; TC rows RED; commit `test(api): RED commit-then-reveal dual-sign (M4-T06r)`; append verify to plan/verified.list.</done>
</task>

<task id="M4-T06" status="pending" files="litmus/src/litmus/api/services/dual_sign.py NEW, litmus/src/litmus/api/routers/changesets.py, litmus/tests/integration/test_dual_sign_override.py"
      test-first="true" budget="~6k">
  <objective>Implement commit-then-reveal dual-sign override for the degraded branch with full trace into the audit chain and sampling-audit list.</objective>
  <context>R4; spec §4.2/§8.3; design.md §"Data model" approval + audit_record; test-cases TC-M4-04b/04c. Wires the M4b SM `dual_sign` predicate.</context>
  <steps>1. dual_sign.py: `submit_sign(changeset, signer, reason)` — persist signer 2's reason, keep signer 1's reason locked until then; enforce Owner+Reviewer distinct signers (reuse approved_by≠produced_by). 2. On both signed → satisfy SM `dual_sign` predicate → `degraded→approved`. 3. Append override + both reasons to audit chain + sampling-audit list. 4. Make M4-T06r green; ruff+mypy clean.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_dual_sign_override.py -q && uv run ruff check src/litmus/api/services/dual_sign.py</verify>
  <done>R4 scenarios pass; TC-M4-04b/04c GREEN; append verify to plan/verified.list; commit `feat(api): commit-then-reveal dual-sign override (M4-T06)`.</done>
</task>
