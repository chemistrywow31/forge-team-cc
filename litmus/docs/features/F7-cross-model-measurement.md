# F7 — Cross-Model Measurement

**Requirements:** R18, R19  
**Related:** R13, R14, R21  
**CLI verbs:** `litmus run --target`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md) · [API Contract](../reference/api-contract.md)

---

## Capability Summary

Cross-model measurement evaluates one standard against multiple candidate models and produces
a single comparison table with quality, cost, and latency columns plus a paired-difference
conclusion. All models in a comparison must share the same standard fingerprint; a
cross-fingerprint comparison is refused with a component diff and a suggested action (R19).

## Quality / Cost / Latency Table (R18, §5.1 rule 8)

`src/litmus/stats/crossmodel.py::cross_model_table()` accepts:

- `standard_fingerprint` — the fingerprint all runs must share.
- `runs` — list of `ModelRun` objects, one per candidate model.

Each `ModelRun` carries:

| Field | Type | Description |
|-------|------|-------------|
| `model_fingerprint` | `str` | Unique identifier for the candidate model config |
| `standard_fingerprint` | `str` | Must match the table's `standard_fingerprint` |
| `quality_scores` | `list[float]` | Per-item scores (0.0–1.0), paired across all models |
| `costs` | `list[Decimal]` | Per-item token cost |
| `latencies` | `list[Decimal]` | Per-item latency in seconds |

The output `CrossModelTable` contains:

- `rows` — one `CrossModelRow` per model with means for quality, cost, and latency.
- `paired_verdict` — a `PairedResult` comparing `runs[0]` (baseline) vs `runs[1]`
  (candidate) on quality scores using `litmus.stats.paired.paired_diff`.
  `None` when fewer than two models are provided.

## Paired-Difference Conclusion (R18, R14)

The paired verdict on the table is the **sole comparison-bearing column** — no two bare
confidence intervals are shown side-by-side as a comparison (R14).

`PairedResult` fields surfaced in the table:

| Field | Description |
|-------|-------------|
| `delta` | `mean(candidate) − mean(baseline)` |
| `ci` | `(lower, upper)` confidence interval for the mean difference |
| `p_value` | Two-tailed paired t-test p-value |
| `significant` | `True` when `p_value < alpha` (default α = 0.05) |

## Cross-Fingerprint Refusal (R19, §5.4)

If any `ModelRun.standard_fingerprint` differs from the `standard_fingerprint` argument
passed to `cross_model_table()`, a `CrossFingerprintError` is raised immediately. The error
message names the conflicting model fingerprint and the mismatched standard fingerprints.
The API converts this to a refusal payload:

```json
{
  "component_diff": "...",
  "suggested_action": "rebuild baseline or open ChangeSet for the new standard fingerprint"
}
```

This refusal applies to both CLI and Web calls (R21, same API payload).

## Baseline Ledger Integrity (R19, §5.4)

Each published fingerprint maps to a frozen `Baseline` result set in the DB. The baseline
table carries no `UPDATE` or `DELETE` grants — it is append-only. All cross-model comparisons
must trace to a Baseline row; a comparison that skips the ledger is rejected before the
query executes.
