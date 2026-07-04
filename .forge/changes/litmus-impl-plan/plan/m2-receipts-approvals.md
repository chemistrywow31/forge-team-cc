# Plan m2-receipts-approvals: litmus-impl-plan M2 — Evidence-receipt guard + no-bypass approve + stale dismissal

Budget: ~14k ≤ 50% usable ctx (16k of 32k) | Tasks: 2 impl + 2 RED | Wave: 1
Depends on: **M2-T01** (fingerprint — a receipt binds to a config fingerprint; R6 voids on change) from
`m2-runner-baseline.md`; and **M1 exit** (`approval` table with `CHECK(approved_by <> produced_by)`,
`evidence_receipt` table, `api/schemas/` contract shapes, `api/app.py`, CLI skeleton). This plan is
**M2 file 3 of 3** (roadmap §3).

Requirements owned: **R5** (approval requires evidence receipt; **batch approval does not exist**),
**R6** (fingerprint change voids receipts + dismisses in-flight approvals). **DoD owned: DoD 1**
(no-bypass approve; missing receipt/attestation → 422). Source spec §8.3 receipt mechanics: evidence
bundle named by API issues `receipt = hash(bundle + fingerprint + viewer + time)`; approve endpoint
requires `version_token + receipts[] + attestation`, missing item → 422 naming it; **approve is single-id,
the batch-approve endpoint does not exist**; fingerprint change → receipt void + in-progress approval
dismissed (GitHub stale-review-dismissal analogue).

## Coverage table (this file)

| R / DoD | Task | Registry TC | Oracle |
|---------|------|-------------|--------|
| R5 (receipt guard, 422 naming, single-id, no batch) | M2-T05 | TC-006, TC-007 | 422 payload names missing item; route enumeration asserts **no batch route** |
| DoD 1 (no-bypass approve; missing receipt/attestation → 422) | M2-T05 | TC-041 (U2 drill, w/ R1) | API 422 on missing item; clean path (receipt+attestation+distinct signer) 200 |
| R6 (fingerprint change voids receipts + dismisses approval) | M2-T06 | TC-008 | receipt `voided_at` set + pending approval `dismissed` on fingerprint change |

Task order (wave=1, one at a time; RED precedes its impl):
1. **M2-T05r → M2-T05** — receipt issuance + approve guard (R5, DoD 1). Depends on M2-T01 (receipt binds
   a fingerprint); no intra-file dep.
2. **M2-T06r → M2-T06** — fingerprint-change void/dismiss (R6). Depends on M2-T05 (needs the issued
   receipt + recorded/pending approval to void and dismiss).
All tasks `skippable=false` (R5/R6 + DoD 1 are M2 exit criteria, roadmap §M2).

---

<task id="M2-T05r" status="pending" files="litmus/tests/integration/test_approvals_api.py NEW, .forge/changes/litmus-impl-plan/test-cases.md" test-first="true" budget="~2k">
  <objective>RED: failing tests proving (a) `POST /approvals` missing a required blocker-level receipt returns HTTP 422 naming the missing receipt with no approval recorded, (b) the enumerated API surface exposes no batch-approve route / no endpoint accepting more than one approval id, and (c) `POST /evidence/receipts` issues a `hash(bundle+fingerprint+viewer+time)` receipt.</objective>
  <context>R5, DoD 1; source spec §8.3 (evidence receipt guard, single-id, no batch) + §8.6 (422 names missing item / 409 conflict shape); design.md §API surface (`POST /approvals {id,version_token,receipts[],attestation}` → 200|422|409, single id, **no batch endpoint**; `POST /evidence/receipts {changeset_id}` → `{receipt}`). Register-status only: annotate the existing **TC-006, TC-007** rows to reference `M2-T05` — do NOT add, renumber, or reword any TC (registry is frozen; only the impl-id linkage is updated).</context>
  <steps>1. In `test-cases.md`, annotate TC-006/TC-007 rows as owned by M2-T05 (linkage only; no new rows). 2. `test_approvals_api.py` (ephemeral Postgres, FastAPI TestClient): TC-006 — POST /approvals with `receipts=[]` (a blocker receipt required) → assert 422 and the body names the missing receipt, and assert zero `approval` rows written. 3. TC-007 — walk `app.routes`, assert no path matches a batch/bulk approve pattern and that the `/approvals` request model rejects a list of ids (single id only). 4. Happy-path + 409: issue a receipt via POST /evidence/receipts, then POST /approvals with `version_token+receipts+attestation` and a distinct signer → 200; a stale `version_token` → assert the 409 conflict shape (actor + time). 5. Confirm all FAIL now (no approvals/receipts routers).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_approvals_api.py -q</verify>
  <done>Tests exist and FAIL (RED) for the right reason (routers absent, not fixture error); TC-006/TC-007 linked to M2-T05; commit `test(approvals): RED receipt guard 422 + no-batch enumeration (M2-T05r)`.</done>
</task>

<task id="M2-T05" status="pending" files="litmus/src/litmus/api/routers/receipts.py NEW, litmus/src/litmus/api/routers/approvals.py NEW, litmus/src/litmus/api/schemas/approvals.py NEW, litmus/src/litmus/api/app.py, litmus/src/litmus/cli/main.py" test-first="true" budget="~5k">
  <objective>Implement receipt issuance and the single-id approve guard so a missing receipt/attestation returns 422 naming it, no batch-approve route exists, and CLI+Web consume one payload (R5, DoD 1), turning M2-T05r green.</objective>
  <context>R5, DoD 1, R21 (same payload); source spec §8.3 + §8.6; design.md §API surface + §CLI map (`litmus std approve --receipt --fingerprint`). Enforcement is API/DB-layer only (design §Approach — no CLI/Web defense gap). Receipt = `hash(bundle + fingerprint + viewer + time)` binding the M2-T01 fingerprint. `approval` table + `CHECK(approved_by<>produced_by)` come from M1 (R1 oracle stays intact).</context>
  <steps>1. `schemas/approvals.py`: `ApproveRequest{id:single, version_token, receipts:list[str], attestation}` (id is one value, never a list — structurally forbids batch), `ReceiptView`, `ConflictResponse{actor,time}`. 2. `routers/receipts.py`: `POST /evidence/receipts` names+hashes the evidence bundle → persists `evidence_receipt(bundle_hash,fingerprint,viewer,issued_at)`, returns the receipt. 3. `routers/approvals.py`: `POST /approvals` — validate `version_token+receipts[]+attestation`; missing item → 422 naming it; stale token → 409 (actor+time); success writes one `approval` (distinct signer enforced by the M1 CHECK). Expose only the single-id route — **register no batch/bulk route**. 4. Register both routers in `app.py`. 5. Wire `litmus std approve --receipt --fingerprint` in `cli/main.py` to the same `/approvals` payload (R21 single source). 6. Run the pytest oracle; `ruff check` new modules.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_approvals_api.py -q && uv run ruff check src/litmus/api/routers/approvals.py src/litmus/api/routers/receipts.py src/litmus/api/schemas/approvals.py</verify>
  <done>TC-006/TC-007 pass; missing receipt → 422 naming it, no batch route in `app.routes`, clean path 200; append verify to `plan/verified.list`; commit `feat(approvals): evidence-receipt guard + single-id approve (M2-T05)`.</done>
</task>

<task id="M2-T06r" status="pending" files="litmus/tests/integration/test_receipts.py NEW" test-first="true" budget="~2k">
  <objective>RED: a failing test proving that when a configuration fingerprint changes from f to f′, every outstanding receipt bound to f is voided, any in-progress (pending) approval holding it is dismissed, and a fresh receipt is then required before approval can proceed.</objective>
  <context>R6; source spec §8.3 ("指紋變更 → receipt 失效 + 進行中簽核作廢", GitHub stale-review-dismissal analogue); design.md §API surface ("On fingerprint change: receipts voided + pending approvals dismissed"). Registry **TC-008** already targets `tests/integration/test_receipts.py::test_fingerprint_change_voids_receipts_and_dismisses_approval` — implement exactly that file::function; do NOT edit the registry row.</context>
  <steps>1. `test_receipts.py` (ephemeral Postgres, TestClient): issue receipt r bound to fingerprint f (via M2-T05 route) and open a pending approval holding r. 2. Mutate the underlying config so its M2-T01 fingerprint becomes f′; invoke the void/dismiss path. 3. Assert r is voided (e.g. `voided_at` set / not usable), the pending approval is `dismissed`, and a subsequent approve with r → rejected requiring a fresh receipt for f′. 4. Confirm it FAILS now (no void/dismiss path yet).</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_receipts.py -q</verify>
  <done>Test exists and FAILS (RED) for the right reason (no void/dismiss path); commit `test(receipts): RED fingerprint-change void + dismiss (M2-T06r)`.</done>
</task>

<task id="M2-T06" status="pending" files="litmus/src/litmus/db/migrations/versions/m2t06_receipt_void.py NEW, litmus/src/litmus/runner/receipts.py NEW, litmus/src/litmus/db/models.py" test-first="true" budget="~5k">
  <objective>Implement the fingerprint-change void/dismiss path — void receipts bound to the old fingerprint and dismiss any in-flight approval holding them — turning M2-T06r green (R6).</objective>
  <context>R6; source spec §8.3; design.md §API surface + §Data model (`evidence_receipt`, `approval`). Depends on M2-T05 (issued receipt + pending approval) and M2-T01 (`fingerprint()` detects the change). Enforcement stays API/DB-layer (design §Approach).</context>
  <steps>1. Migration `m2t06_receipt_void.py`: add `evidence_receipt.voided_at TIMESTAMP NULL` and an `approval.status` (pending|recorded|dismissed) column with a working idempotent upgrade/downgrade. 2. `runner/receipts.py`: `void_on_fingerprint_change(session, artifact, new_fingerprint)` — set `voided_at` on every receipt whose bound fingerprint ≠ new_fingerprint for that artifact, and flip any `pending` approval holding a now-voided receipt to `dismissed`. 3. `db/models.py`: map the new columns; invoke the void path from the config-fingerprint mutation point (event/service) so a fingerprint change triggers it. 4. Run the pytest oracle (receipt voided + approval dismissed + fresh-receipt required); `ruff check` new module + models.</steps>
  <verify>cd litmus && uv run pytest tests/integration/test_receipts.py -q && uv run ruff check src/litmus/runner/receipts.py src/litmus/db/models.py</verify>
  <done>TC-008 passes; fingerprint change voids receipts + dismisses the pending approval + forces a fresh receipt; append verify to `plan/verified.list`; commit `feat(receipts): fingerprint-change void + stale-approval dismissal (M2-T06)`.</done>
</task>

---

## M2 completion note (roadmap §M2 allocation — closed across the 3 M2 plan files)

With this file, milestone M2's full R/DoD allocation is owned by an authored task:

| Owned | Task | Plan file |
|-------|------|-----------|
| R19 (Baseline append-only + cross-fingerprint refusal) | M2-T02 | m2-runner-baseline.md |
| R5 (receipt guard, 422 naming, no batch) | M2-T05 | m2-receipts-approvals.md |
| R6 (fingerprint change voids receipts + dismisses approval) | M2-T06 | m2-receipts-approvals.md |
| DoD 1 (no-bypass approve; missing receipt/attestation → 422) | M2-T05 (+ M1 R1 CHECK) | m2-receipts-approvals.md |
| Fingerprint foundation (shared by R6/R19) | M2-T01 | m2-runner-baseline.md |
| Runner + Adapters + queue worker (infra) | M2-T03, M2-T04 | m2-runner-adapters.md |

M2 task range used: **M2-T01…M2-T06** (within the roadmap §3 `M2-T01…M2-T29` allocation; T07+ free).
DoD 1 traceability (progress-management §3): DoD 1 | R1(M1), R5(M2-T05) | M2 | **M2-T05** | U2 | pending.

## Seam notes (for the conductor / plan-checker)
- **`approval` / `evidence_receipt` tables**: assumed present from **M1 exit**. M2-T05 adds routers only;
  M2-T06's migration adds two columns (`voided_at`, `status`). If M1's `approval` lacks the
  `CHECK(approved_by<>produced_by)`, R5/DoD 1's distinct-signer leg is BLOCKED on an M1 gap — escalate,
  do not add the CHECK here (M1 R1 ownership).
- **"pending approval" model**: M2-T06 introduces `approval.status` to represent an in-flight approval
  eligible for dismissal. If M1 modeled in-flight approvals as a distinct table, M2-T06 must target that
  table instead — a resolvable seam flagged for the implementer to confirm against the M1 head before
  writing the migration.
- **DoD 1 full proof** is the U2 human drill (TC-041) at the M2 UAT gate (real standard draft→published,
  no bypass); the automated M2-T05 tests are its API/DB oracle leg, not a substitute for the drill.
</content>
