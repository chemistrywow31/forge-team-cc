# notes-code-review-m3-iter1 — M3 diff-vs-spec 審查(第 1 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId aa5a8af489cd0dde4),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-6-build-m3.
> Review range: cddn 6259a32..4f01ed4 (20 commits) on meet_ver_v2. Persisted verbatim by conductor.

VERDICT: NEEDS_WORK

EVIDENCE (verified by reading source + tracing):
- [R-05] satisfied: `$text:{$search}` replaces escaped `$regex` (notes.service.ts:67); text index added, 5 compound indexes intact (note.schema.ts:75-78). Sanctioned test re-point c202406 asserts new contract, no weakening.
- [R-07] satisfied + race sound: speculative `/users/me` (use-target-user.ts:124) guarded by `requestSeqRef`; on note-resolve the effect re-runs, stale speculative result discarded via `isCurrentRequest()` — a different-target note's divination-profile wins (traced :138-162).
- [R-08 FE] satisfied: every-5th-autosave version POST (use-workbench.ts:137-141); counter per-hook-instance, manual save untouched, noteUpdatedAtRef still advances every PATCH (R-04 safe).
- [R-08 BE] satisfied: all 9 tree mutators call bustTreeCache(); snapshot-hint guarded version<=targetVersion, different/patch/over-version edges fall back to $lte correctly (versioning.service.ts:258-276). Cadence unchanged.
- [R-10] satisfied: Zustand singleton → per-hook useState, API identical (use-transcription.ts:35-59).
- [R-11] satisfied + honest test: RecordingPanel kept-mounted hidden (side-panel.tsx:341-347); cleanup spy not called. Idle by default → keep-mount CPU cost negligible.
- [R-19] PARTIAL: badge + admin ROLE token'd; light-theme contrast OK. BUT settings error TEXT still text-red-600 (finding 1).
- [R-20] satisfied for //, javascript:, %2f-encoded; residual backslash vector (finding 2).
- Out-of-range WIP: use-target-user.test.ts untracked (??), NOT in diff; committed workbench-parallel-load.test.tsx covers R-07. Confirmed.
- Test edits: only in test(...) commits (c202406, 1facba2); pinned outputs unchanged — no assertion weakened.

FINDINGS:
1. [JUDGMENT][med] R-19 incomplete — settings error messages still hardcoded text-red-600 (profile-settings.tsx:382,421,460) + success text-green-600; spec R-19 scenario names settings 錯誤訊息 explicitly. RED test only pinned the admin badge → error-text passed untested. Fix: token-route + add className assertion on the error paragraphs.
2. [JUDGMENT][med][uncertain] R-20 open-redirect — isSafeInternalPath accepts backslash paths e.g. /\evil.com. Practical risk low (Next router.replace = internal pathname), but incomplete defense-in-depth. Fix: reject/normalize backslash.
3. [JUDGMENT][low→med] R-11 flag scope — audioEnabled=false now mounts RecordingPanel (hidden) where old conditional never reached it. Idle so not high, but widens the disabled-flag surface. Fix: keep-mount only when audioEnabled.

MECHANICAL: none required (prettier reflow verified logic-free).

SCOPE-CHECK: none — all 26 changed files trace to M3 tasks; 3 numerology WIP tests remain untracked, not swept.

ORACLE NOTE (conductor): fe suite 55 files: 54 pass; the 1 failing file (2 tests) is the owner's PRE-EXISTING UNTRACKED WIP use-target-user.test.ts asserting the pre-R-07 serial behavior the approved spec removed — out of range, hands off, presented at GATE M3 as a decision item. fe/be type-check 0; be unit 36; be e2e 298.

CONDUCTOR RULING (2026-07-10): findings 1-3 fixed IN BUILD, no spec change — (1) closes a spec-named gap; (2) hardens the already-specified guard; (3) restores the flag semantics M3-T06 itself established. Fix pair: M3-F1r (fresh test-engineer, three assertion-tightenings across profile-settings-error-display / auth-redirect / side-panel-recording-persist tests) → M3-F1 (implementer, three-point fix). Mini re-review then GATE M3.

STATUS: DONE_WITH_CONCERNS
