# notes-code-review-m2-iter1 — M2 diff-vs-spec 審查(第 1 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a26217cc497d71820),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-5-build-m2.
> Review range: cddn f70eb3c..5dcdc71 (12 commits) on meet_ver_v2. Persisted verbatim by conductor.

VERDICT: NEEDS_WORK

EVIDENCE (verified, not assumed):
- [R-04 BE] satisfied: stale expectedUpdatedAt → 409 CONFLICT, epoch-ms normalized, `expectedUpdatedAt` destructured out of `$set` via `...changes` (notes.service.ts:172-193). Absent-param path byte-identical (guard skipped). e2e asserts stale-body NOT persisted (notes.e2e-spec.ts:672-680). SOUND — no legit save bounces, no stale save passes.
- [R-04 FE] satisfied + staleness concern RESOLVED: `noteUpdatedAtRef` advanced on initial fetch (use-workbench.ts:93) AND on save-ack (:56-58). Version-restore uses `onNoteRefresh={refetch}` (workbench-layout.tsx:417); `refetch` bumps `fetchTick` re-running the SAME ref-setting apiFetch (:100,108) — ref does NOT go stale. Conflict retains pending edits (:137). WW#14 honored.
- [R-01/R-02/R-03] satisfied: Versions tab uncommented preserving flag logic (side-panel.tsx:305); restore gated by danger ConfirmDialog (version-timeline.tsx:95-109); trash panel + undo toast wired to existing endpoints, backend untouched.
- Preserve-lines honored: four→five SaveStatus (extend), ApiError.code, ConfirmDialog reuse, snapshot-clear all intact.

FINDINGS:
1. [JUDGMENT][med] TC-R03-03 (trash-bin.test.tsx:161-175) dishonest: NoteCard mocked to null so delete→confirm→toast path unreachable; toast text renders unconditionally (`{!showTrashPanel && ...}`, opacity-gated by `lastDeletedId`) so `getByText(/已移至回收站/)` passes at initial render with NO delete; `復原` click fires `restoreNote('')` (empty id) yet `toHaveBeenCalled()` passes. Asserts always-rendered DOM, not spec behavior. Fix: honest flow assertions (tightening).
2. [JUDGMENT][med] Delete-while-trash-panel-open loses undo: toast suppressed (`!showTrashPanel`) AND `deleteNote` refetches only the MAIN list, not the trash instance (use-notes.ts:80-83) — deleted note invisible in the open panel; undo unreachable until manual reopen. R-03 scenario 2 not guaranteed in this state.
3. [MECHANICAL][low] Orphan i18n keys: en `dashboard.restore` / zh `dashboard.undoRestore` cross-locale mismatch, neither referenced. Remove both.
4. [JUDGMENT][low] Literal-CJK i18n keys (回收站/已移至回收站/復原) resolve both locales but break the semantic-key convention in the same file. Recommend normalizing to trashBin/movedToTrash/undoRestore (movedToTrash + trashBin already exist both locales).
5. [low] restoreNote from the trash panel refreshes main list but not trash list (two hook instances, use-notes.ts:84-87) — restored note lingers in open panel until reopen.

Adjudications: (1) BE compare SOUND. (2) FE ref lifecycle SOUND. (4) unconditional trash fetch per dashboard render = real but low; lazy-load candidate later. (5) → finding 2. (6) modal focus-trap correctly deferred to M4.

SCOPE-CHECK: all 14 files trace to M2 tasks; untracked cruft NOT swept; tsconfig.tsbuildinfo = build artifact; commit messages conform.

NEEDS_WORK basis: findings 1 (test honesty) + 2 (R-03 scenario gap), both med. R-04 core is ship-quality.

CONDUCTOR RULING (2026-07-10): fix pair in-build — M2-F2r: test-engineer (T05r author, continuation) REWRITES trash-bin tests with STRICTER honest assertions (no-toast-at-initial-render; real delete flow → toast + restoreNote(deleted id); delete-while-panel-open → undo reachable) expected RED vs current code; M2-F2: implementer fixes dashboard-view/use-notes (toast conditionally rendered not opacity-hidden; undo reachable when panel open — render toast regardless AND refetch trash instance on delete/restore, resolving findings 2+5; normalize CJK keys + remove orphans, findings 3+4). Assertion-tightening by the test's owner sanctioned by this review — no spec change involved (spec scenario unchanged). Fresh mini re-review after.

STATUS: DONE_WITH_CONCERNS
