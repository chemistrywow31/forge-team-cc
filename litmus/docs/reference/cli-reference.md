# CLI Reference — `litmus`

**Requirements:** R20, R21, R22  
**Spec:** §8.2 CLI command map  
**Design:** design.md §"CLI command map (§8.2 — same API as Web)"  
**Note (R21):** Every enforcement guard lives at the API/DB layer.
CLI and Web consume the same payload with no defense gap.

---

## Global Usage

```
litmus <command> [<verb>] [flags]
```

Exit codes: `0` success, `1` usage or not-yet-implemented stub,
HTTP status code on API rejection (e.g. `422`, `409`).

---

## `litmus std` — Standard Version Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `new` | Create a new StandardVersion draft | stub (M2+) |
| `submit` | Submit a draft for review | stub (M2+) |
| `publish` | Publish an approved StandardVersion | stub (M2+) |
| `approve` | Approve a StandardVersion (R5, R21) | implemented (M2) |

### `litmus std approve`

Routes through `record_approval_guarded` — the single-source guard shared
with `POST /approvals` (R21).

```
litmus std approve \
  --id <UUID>             # subject UUID (required)
  --version-token <TOKEN> # current fingerprint token (required)
  --receipt <HASH>        # blocker-level evidence receipt hash (repeatable)
  --approved-by <ID>      # approver identity (required)
  --produced-by <ID>      # producer identity (required; R1 CHECK: must differ)
  --attestation <TEXT>    # human attestation text (required)
  --db-url <URL>          # database connection URL (required)
  [--fingerprint <FP>]    # component fingerprint (optional)
```

**Rejection codes:**

- `422` — `receipts[]` empty, `version_token` blank, or `attestation` blank
  (body: `{"missing": "<field>", "reason": "..."}`)
- `422` — `approved_by == produced_by` (R1 DB CHECK violation)
- `409` — subject already has a recorded approval
  (body: `{"actor": "<id>", "time": "<iso>"}`)

Prints `approved` on success. Prints the rejection reason to stderr on failure.

---

## `litmus dataset` — Dataset Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `label --assign <ID>` | Assign a labeller to items | stub (M3+) |
| `kappa` | Compute inter-rater agreement (κ) | stub (M3+) |
| `promote` | Promote silver set to golden set | stub (M3+) |

---

## `litmus judge` — Judge Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `calibrate` | Run calibration; produce P/R report (R11) | stub (M3+) |

---

## `litmus run` — Evaluation Run Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `--target <CONFIG>` | Start an evaluation run | stub (M4+) |
| `abort <ID>` | Abort a run (R22 — CLI only; absent from report pages) | stub (M4+) |

**R22 note:** Mid-run abort is a CLI action only. No abort control exists
on any report page.

---

## `litmus change` — ChangeSet Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `open` | Open a new ChangeSet (R13) | stub (M4+) |
| `status` | Show ChangeSet status summary | stub (M4+) |
| `show <ID> [--evidence]` | Show ChangeSet details; `--evidence` includes evidence | stub (M4+) |

---

## `litmus replay` — Historical Replay / Backtest

```
litmus replay [--window <DURATION>]
```

`--window` accepts a duration string such as `30d` (default 30 days). Triggers
the N-day backtest over production output scored by old and new standards, producing
a flip report (R17). Status: stub (M5+).

---

## `litmus baseline` — Baseline Ledger

| Verb | Synopsis | Status |
|------|----------|--------|
| `show` | Show baseline summary | implemented (M2 route stub) |
| `verify <FINGERPRINT>` | Verify baseline integrity for a fingerprint | implemented (M2 route stub) |

Cross-fingerprint comparisons are refused with a component diff and suggested
action (`rebuild-baseline` or `open-ChangeSet`). See
[API Contract](api-contract.md) §Cross-Fingerprint Refusal.

---

## `litmus audit` — Audit Chain Management

| Verb | Synopsis | Status |
|------|----------|--------|
| `export [--range <RANGE>]` | Export verifiable audit bundle to stdout (R20, DoD 5) | implemented (M5) |

```
litmus audit export [--range <RANGE>]
```

Prints a self-contained JSON bundle to stdout. The bundle can be verified by
any third party without the live system (see [F8 Audit Chain](../features/F8-audit-chain.md)).

**Bundle format:**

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

---

## Same-Payload Guarantee (R21)

Every enforcement guard (approval receipt check, R1 duty-separation, R19
cross-fingerprint refusal) lives at the API/DB layer.
CLI and Web consume the same Pydantic schemas from
`src/litmus/api/schemas/` and the same guard functions from
`src/litmus/api/routers/`.
No CLI-only or Web-only bypass path exists.

---

## Related Docs

- [API Contract](api-contract.md) — HTTP endpoint shapes and error payloads
- [A11y Contract](a11y-contract.md) — accessibility requirements for Web surfaces
- [F1 Five-Piece Standard](../features/F1-five-piece-standard.md) — `std` verbs
- [F5 Regression Gate](../features/F5-regression-gate.md) — `change` verbs
- [F6 Historical Replay](../features/F6-historical-replay.md) — `replay` verb
- [F8 Audit Chain](../features/F8-audit-chain.md) — `audit export`
