# F6 — Historical Replay

**Requirements:** R17  
**Related:** R2, R21  
**CLI verbs:** `litmus replay --window 30d`  
**Reference docs:** [CLI Reference](../reference/cli-reference.md)

---

## Capability Summary

Before a StandardVersion in `approved_direction` can be published, the system requires a
mandatory impact replay over the last N days (default 30) of production output. The replay
scores samples against both the old and the new standard, reports flip rate, flip
distribution by slice, and the interception-rate change. Attempting to publish without a
completed replay report is blocked at the state-machine guard.

## Publish Guard (R17, R2)

The `baselined → published` transition in `StandardVersionSM` is guarded by
`replay_report_id` — a `ReplayReportRecord` UUID that must reference a completed replay for
the version being published. The guard is enforced in
`src/litmus/statemachine/standard_version_sm.py`. Passing `replay_report_id=None` to the
guard inputs raises `GuardFailed` and the state remains `baselined`.

## Replay Engine (R17, §5.3)

`src/litmus/replay/backtest.py::run_replay()` accepts:

- `version_id` — UUID of the `StandardVersion` under evaluation.
- `window_days` — look-back window (default 30).
- `scored_samples` — list of `{slice, old_verdict, new_verdict}` dicts drawn from
  `run_result` records covering the window period.
- `db` — open SQLAlchemy `Session`; the `ReplayReportRecord` is committed inside the call.

### Metrics Computed

| Metric | Description |
|--------|-------------|
| `flip_rate` | Fraction of samples where `old_verdict ≠ new_verdict` |
| `flip_distribution` | Per-slice counts: `{slice: {pass_to_fail, fail_to_pass}}` |
| `interception_rate_change` | `new_fail_rate − old_fail_rate` across all samples |
| `pass_to_fail_count` / `pass_to_fail_base` | Items that flipped PASS→FAIL |
| `fail_to_pass_count` / `fail_to_pass_base` | Items that flipped FAIL→PASS |

### Return Value

`run_replay()` returns a `ReplayReport` dataclass with all computed fields and the persisted
`id` (UUID). The `id` is passed as `replay_report_id` in the `GuardInputs` that unlocks the
`baselined → published` transition.

## Report Page

The replay report is rendered server-side by
`src/litmus/api/services/report_render.py::render_replay_report()`. The route
`GET /replay/{version_id}` serves the `replay_report.html` template (Jinja/htmx). A
direction-split view allows drill-down to individual flip cases via the
`GET /replay/{version_id}/case/{case_id}` fragment route.

The report page is **read-only** — no write controls are available (R22). The only action
available from the replay page is navigating to the approval inbox to initiate publish.

## CLI Usage

```
litmus replay --window 30d
```

The `--window` flag sets the look-back period in days. The CLI passes the same API payload
as the Web UI (`POST /replay`) and receives the `ReplayReport` id in the response. The same
payload is consumed by both CLI and Web (R21).
