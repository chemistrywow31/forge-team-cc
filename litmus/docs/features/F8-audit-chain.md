# F8 — Audit Chain

**Requirements:** R20  
**Related:** R1, R4, R21  
**CLI verbs:** `litmus audit export --range`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md)

---

## Capability Summary

Every governance action and evaluation Run appends a seven-element audit record to an
SHA-256 hash chain. The chain is append-only and independently verifiable — a third party
can verify the chain from a standalone export bundle without access to the live database
or the Litmus service.

## Seven-Element Record Schema (R20, §5.4)

Each `audit_record` row carries exactly these seven fields:

| Field | Description |
|-------|-------------|
| `seq` | Sequential record number (0-based; genesis = 0) |
| `prev_hash` | SHA-256 hex digest of the previous record (genesis = 64 hex zeros) |
| `this_hash` | SHA-256 of `prev_hash_bytes ∥ canonical(payload)` |
| `payload` | JSONB body of the governance action or Run event |
| `separation_of_duties` | `bool` — `False` for 1-person deployments (R1) |
| `sampling_audit` | Sampling-audit tag (`"none"` for routine records, override ref otherwise) |
| `action-envelope` | Envelope metadata (actor, timestamp, action type) |

The hash formula is:

```
this_hash = SHA-256(prev_hash.encode() || json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
```

Implemented in `src/litmus/audit/hashchain.py`. The genesis record uses the fixed zero-seed
(`"0" * 64`) as `prev_hash` so a third party can replay the chain from first principles.

## Append-Only Guarantee (R20)

The `audit_record` table is written with no `UPDATE` or `DELETE` grants at the DB layer.
`hashchain.append()` and `hashchain.genesis()` are pure functions (no DB I/O); DB
persistence is handled by the audit router (`src/litmus/api/routers/audit.py`) which
only calls `session.add()`, never `session.merge()` or bulk updates.

## Standalone Export (`litmus audit export`) (R20, DoD 5)

`src/litmus/audit/export.py::build_export_bundle()` produces a self-contained
JSON-serialisable bundle:

```json
{
  "records": [ ... ],
  "genesis_seed": "0000...0000",
  "verifier_metadata": {
    "schema_version": "1",
    "hash_algorithm": "sha256",
    "chain_formula": "sha256(prev_hash_bytes || canonical_json(payload))"
  }
}
```

The bundle carries everything a third party needs; no live DB or service is required.

### Standalone Verification

`standalone_verify(bundle)` recomputes `this_hash` for every record using only the Python
standard library (`hashlib` + `json`). It returns `(True, None)` when the chain is intact
or `(False, seq)` at the first tampered link.

The module is also runnable as a CLI command without the full Litmus package installed:

```
python -m litmus.audit.export verify <bundle.json>
```

Exit codes: `0` = chain intact, `1` = tampered (tampered seq printed to stderr), `2` = usage error.

## Audit Tab (§8.3)

The audit tab at `GET /audit/tab` (implemented in `src/litmus/api/services/audit_view.py`)
surfaces the append-only record list and the QA sampling action (`POST /audit/sampling`).
The tab is rendered server-side (Jinja/htmx) and is read-only — no write controls except
the sampling-audit action are present on this page (R22).

## Scope of Records

The following events append audit records:

- All approval actions (standard and ChangeSet approvals, including dual-sign overrides).
- All evaluation Runs (start, completion, cost).
- Golden-set governance events (promotion, contamination flags).
- Judge calibration events (pass/fail, version pin changes).
- Replay report generation.
- Weekly canary drift detections.
