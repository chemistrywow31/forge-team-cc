# F4 — Judge Instrumentation

**Requirements:** R11, R12  
**Related:** R13, R15  
**CLI verbs:** `litmus judge calibrate`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md)

---

## Capability Summary

Litmus treats the LLM judge as a measurement instrument. Before any scoring run proceeds,
the judge must pass calibration against the golden set. The judge model version is pinned,
its temperature is locked, and any change to model, prompt, or parameters forces
recalibration.

## Calibration Before Scoring (R11)

A `JudgeConfig` record carries a `fingerprint` (hash of model + version + prompt + params)
and a `judge_calibration` record with `precision`, `recall`, and `passed` flag.

A scoring `Run` is refused if:

- No `judge_calibration` row exists for the `JudgeConfig`, **or**
- The calibration's `passed` flag is `False` (precision or recall below threshold).

The refusal is enforced in `src/litmus/judge/calibration.py` before the runner dispatches
any judge calls. The `litmus judge calibrate` command runs the calibration evaluation and
writes the P/R report; only after `passed = True` does the system accept scoring runs.

## Version Pin (R11)

The `judge_config` table stores `model` and `version` as separate columns. The fingerprint
is `UNIQUE` on `(model, version, prompt_hash, params_hash)`. Once a `JudgeConfig` is
calibrated, its fingerprint is frozen; scoring runs reference the fingerprint, not a mutable
model name. Provider model upgrades that change behavior are detected by the weekly canary
(R15) via fingerprint drift.

## Temperature Lock 0–0.1 (R12)

Every judge invocation checks the `temperature` parameter before dispatching to the Provider
Adapter. Any value outside the range `[0.0, 0.1]` is refused — the system does not silently
clamp; it raises an error so the misconfiguration is visible. This lock applies to all
adapters (`anthropic`, `openai`, `openai_compat`) uniformly, implemented in
`src/litmus/runner/adapters/`.

Rationale: temperature > 0.1 introduces scoring variance that undermines the paired
difference test's statistical guarantees (R14). The lock is a hard requirement, not a
recommended default.

## Recalibration on Change (R11)

When any of the following fields of a `JudgeConfig` changes:

- `model`
- `version` (provider-reported)
- `prompt`
- any value in `params`

…the fingerprint changes, the existing calibration is **not** transferred to the new
fingerprint, and all scoring runs referencing the new config are blocked until a fresh
`litmus judge calibrate` run passes P/R for that fingerprint. This prevents silent
judge drift from affecting scored results without a paper trail in the audit chain.

## Weekly Canary (R15)

A canary worker (`src/litmus/workers/canary_worker.py`) runs weekly against a stable
reference item set using a pinned `JudgeConfig`. If the provider silently upgrades the
underlying model and behavioral drift is detected (score distribution shift or fingerprint
change), the canary raises a regression trigger requiring a new `JudgeConfig` and
recalibration before scoring resumes.
