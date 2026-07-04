# API Contract — UX API (§8.6)

**Requirements:** R5, R6, R16, R19, R21  
**Spec:** §8.6 API contract shapes  
**Design:** design.md §"API surface (§8.6 contract shapes)"  
**Note (R21):** CLI and Web consume the same payload schemas.
No second semantics, no defense gap.

---

## `POST /approvals` — Approve a Subject

Single-id approval guard. No batch or bulk endpoint exists (R5).

**Request body:**

```json
{
  "id": "<uuid>",
  "version_token": "<string>",
  "receipts": ["<hash>", "..."],
  "attestation": "<string>"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | UUID | yes | Subject UUID (one value; batch structurally forbidden by type) |
| `version_token` | string | yes | Current fingerprint token — proves the approver saw this version |
| `receipts` | string[] | yes | All blocker-level evidence receipt hashes (R5) |
| `attestation` | string | yes | Human attestation text |

**Responses:**

| Status | Body | Condition |
|--------|------|-----------|
| `200` | `{"status": "approved"}` | Approval recorded |
| `422` | `{"missing": "receipt", "reason": "..."}` | `receipts[]` is empty |
| `422` | `{"missing": "version_token", "reason": "..."}` | `version_token` is blank |
| `422` | `{"missing": "attestation", "reason": "..."}` | `attestation` is blank |
| `422` | `{"error": "approval_rejected", "reason": "..."}` | R1 CHECK: `approved_by == produced_by` |
| `409` | `{"actor": "<id>", "time": "<iso>"}` | Subject already has a recorded approval |

**R6 note:** When a configuration fingerprint changes, all outstanding receipts
for the affected artifact are voided and any in-progress approval is dismissed.
The caller must obtain a fresh receipt before resubmitting.

**Implementation:** `src/litmus/api/routers/approvals.py::record_approval_guarded`

---

## `POST /evidence/receipts` — Issue an Evidence Receipt

Issues a receipt hash for a changeset. The receipt binds the bundle, fingerprint,
viewer, and issue time.

**Request parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `changeset_id` | UUID | yes | UUID of the changeset being receipted |
| `viewer` | string | no | Viewer identity (default `"anonymous"`) |
| `fingerprint` | string | no | Configuration fingerprint (default `""`) |

**Response:**

```json
{
  "receipt": "<64-char hex SHA-256>"
}
```

**Receipt formula:**

```
sha256(bundle_hash | fingerprint | viewer | issued_at_iso)
```

where `bundle_hash = sha256(str(changeset_id))`.

**Implementation:** `src/litmus/api/routers/receipts.py::issue_receipt`

---

## `GET /runs/{id}/progress` — Run Progress Polling

Returns the current progress of an evaluation run. The Web UI polls this
endpoint (5 s interval with backoff; BC3 — polling not SSE).

**Response:**

```json
{
  "done": 42,
  "total": 246,
  "slice": "<slice-name>",
  "failed": 0,
  "cost_so_far": "0.1234"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `done` | int | Items evaluated so far |
| `total` | int | Total items in the run plan |
| `slice` | string | Current slice being evaluated |
| `failed` | int | Items that failed evaluation |
| `cost_so_far` | string | Cumulative cost as a decimal string (R16) |

**Implementation:** `src/litmus/api/routers/` (progress endpoint, M4+)

---

## `GET /baseline/{fingerprint}` — Show Baseline Entry

Returns a baseline ledger entry for the given fingerprint.

**Response (stub; full read in M2-T03+):**

```json
{
  "fingerprint": "<sha256>",
  "status": "<message>"
}
```

**Implementation:** `src/litmus/api/routers/baseline.py::show_baseline`

---

## `GET /baseline/{fingerprint}/verify` — Verify Baseline Integrity

Verifies that the stored result set matches the declared fingerprint.

**Response (stub; integrity check in M2-T03+):**

```json
{
  "fingerprint": "<sha256>",
  "verified": false,
  "status": "<message>"
}
```

**Implementation:** `src/litmus/api/routers/baseline.py::verify_baseline`

---

## Cross-Fingerprint Refusal (R19)

Direct score comparison across different fingerprints is refused.
The refusal payload names what changed and suggests a remediation.

**Refusal response:**

```json
{
  "component_diff": {
    "<key>": ["<value-a>", "<value-b>"]
  },
  "suggested_action": "rebuild-baseline | open-ChangeSet"
}
```

`suggested_action` is `"rebuild-baseline"` when runner-config components
(`model_id`, `model_version`, `params`, `judge_fingerprint`) differ;
`"open-ChangeSet"` when only spec/dataset components differ
(`prompt`, `rubric_version`, `dataset_version`).

**Implementation:** `src/litmus/api/routers/baseline.py::compare_fingerprints`

---

## List Endpoints — Pagination and Filter Params

All list endpoints (approvals, runs, changesets, standards) accept the
same-payload pagination and filter parameters for both CLI and Web (R21):

| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | int | Page number (1-based) |
| `per_page` | int | Items per page |
| `status` | string | Filter by status value |
| `since` | ISO date | Filter records after this date |

---

## Fingerprint Invalidation Events (R6)

When a configuration fingerprint changes:

1. All `evidence_receipt` rows for the affected artifact are voided (fingerprint
   no longer matches).
2. Any in-progress approval referencing a voided receipt is dismissed.
3. The approver must call `POST /evidence/receipts` to obtain a fresh receipt
   before resubmitting via `POST /approvals`.

---

## Related Docs

- [CLI Reference](cli-reference.md) — `litmus` command map (§8.2)
- [A11y Contract](a11y-contract.md) — Web surface accessibility requirements
- [F1 Five-Piece Standard](../features/F1-five-piece-standard.md) — approval payload context
- [F5 Regression Gate](../features/F5-regression-gate.md) — ChangeSet endpoints
- [F8 Audit Chain](../features/F8-audit-chain.md) — audit export endpoint
