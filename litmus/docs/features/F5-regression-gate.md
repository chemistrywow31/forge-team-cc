# F5 — Regression Gate

**Requirements:** R3, R4, R13, R14, R15, R16  
**Related:** R1, R5, R6, R21  
**CLI verbs:** `litmus change open` · `litmus change status` · `litmus change show <id> --evidence`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md) · [API Contract](../reference/api-contract.md)

---

## Capability Summary

The regression gate evaluates every tracked change against the current Baseline using a
paired-difference statistical test. Any change to prompt, model, rubric, dataset, or judge
opens a ChangeSet, runs a full regression, and classifies the result into one of three
outcomes: `passed`, `degraded`, or `failed`. Classification is system-computed from
regression results; no actor may assert a bypass or flag an override on a `failed` ChangeSet.

## Trigger Matrix (R13, §5.1)

Every `diff_kind` maps to a fixed set of declared actions:

| `diff_kind` | Declared actions |
|-------------|-----------------|
| `prompt`    | `full_regression`, `paired_diff` |
| `model`     | `full_regression`, `three_column_report` |
| `rubric`    | `judge_recalibration`, `replay_trigger` |
| `dataset`   | `baseline_invalidation`, `contamination_check` |
| `judge`     | `meta_regression`, `scoring_blocked_until_recalibrated` |

The trigger matrix is implemented in `src/litmus/api/services/regression.py::_TRIGGER_ACTIONS`.
An unrecognised `diff_kind` is rejected with a `ValueError`.

## Full Regression + Paired Difference (R13, R14)

When a ChangeSet opens, `open_changeset()` in `regression.py`:

1. Looks up the current Baseline (`Baseline` row in the DB).
2. Extracts per-item scores from `baseline.result_set_ref` (JSON).
3. Computes a paired difference per slice using `litmus.stats.paired.paired_diff`.
4. Stores the result in `changeset.stat_conclusion` (JSONB).

The paired difference produces:

- `delta` — mean(new) − mean(baseline)
- `ci` — confidence interval at (1 − α) confidence (default α = 0.05)
- `p_value` + `significant` flag

Overlapping-CI comparison is structurally forbidden — `litmus.stats.paired.compare()` always
raises `OverlappingCIComparisonError`. The paired Δ column with CI is the sole
comparison-bearing column in every report (R14).

## Sample Size and Bootstrap (R14)

For slices with n < 100, `litmus.stats.bootstrap.choose_method()` routes to bootstrap CI
rather than the normal-approximation path. The default sample plan targets n ≈ 246.
K-resampling (default K = 3) is implemented in `src/litmus/stats/resampling.py`.

## Layered Triggering: Smoke Before Full (R16)

`src/litmus/runner/scheduler.py::plan_regression()` applies a two-stage plan for small diffs:

1. A `smoke_slice` job runs first.
2. A `full` job is created with `requires="smoke_slice"` — it is dispatched only after
   smoke passes.

For non-small diffs, a single unconditional `full` job is returned. The cumulative cost
figure is surfaced on every run report (R16, `run.cost_so_far` field).

## Non-Negotiable Regression — Terminal (R3)

When a regression shows any `non_negotiable` dimension degraded, `changeset_sm.classify()`
returns `ChangeSetState.failed`. The `TRANSITIONS` table in `changeset_sm.py` has no outgoing
edge from `failed` — this is a structural guarantee, not a runtime guard. No endpoint,
CLI verb, or UI control reaches `approved` from `failed`; the only exit is a new corrected
ChangeSet.

## General-Dimension Degradation — Dual-Sign Override (R4)

When only general (non-`non_negotiable`) dimensions degrade, `classify()` returns `degraded`.
The `degraded → approved` edge exists in `TRANSITIONS` but is gated by `_require_dual_sign`:

- A single signer cannot advance a `degraded` ChangeSet to `approved`.
- The second signer commits an independent reason before the first signer's reason is
  revealed (commit-then-reveal, implemented in `src/litmus/api/services/dual_sign.py`).
- Both reasons plus the override are appended to the audit chain and added to the
  sampling-audit list (R4, R20).

## Weekly Canary (R15)

A canary worker (`src/litmus/workers/canary_worker.py`) runs weekly using a pinned
`JudgeConfig`. If the provider silently upgrades the underlying model and behavioral drift
is detected (score distribution shift or fingerprint change), the canary raises a regression
trigger. All diffs raised by a canary trigger flow through the same ChangeSet + regression
gate path as manually declared changes.
