# M2: cddn-ux-optimization — Data safety + core UX (high risk)
Reqs: R-04 (opus) R-01 R-02 R-03 | Wave: 1 | Overnight-safe: NO (data-safety judgment)
Commit repo: `/Users/wow/wrk/side_proj/cddn` (its own git). Commit format `{type}({scope}): {summary} (M2-T##)`.
Gate rhythm: **per-requirement human gate** (each of R-04/R-01/R-02/R-03 is high-risk and gets its own gate). Depends on: M1 complete + GATE M1 approved. OQ-3 (Versions tab restore) already RESOLVED restore → R-01/R-02 in scope.

> Segmented into Plan-blocks A/B/C, each ≤3 tasks and independently ≤50% implementer budget. R-04 is split into a backend task (409 contract) and a frontend task (conflict state) — never merged (frontend/backend separation rule). Both R-04 tasks route to opus (cross-layer conflict semantics + irreversible-data judgment — the only requirement where a wrong call silently destroys user work). Every task RED-paired.

---

## Plan-block A — R-04 backend optimistic lock (opus, 409 contract)

<task id="M2-T01r" files="/Users/wow/wrk/side_proj/cddn/packages/backend/test/notes.e2e-spec.ts" skippable="false">
  <objective>RED: e2e asserts PATCH /notes/:id with a stale expectedUpdatedAt returns 409 CONFLICT and does NOT mutate the note, while a current expectedUpdatedAt returns 200 and updates.</objective>
  <context>R-04 scenarios (both Given/When/Then); design.md §群A; assessment T3 evidence `notes.service.ts:167`. Extends the existing notes.e2e-spec.ts (Jest+supertest+mongo-memory-server). RED must fail now (no expectedUpdatedAt handling → stale PATCH currently succeeds/overwrites).</context>
  <steps>1. Add an e2e case: create a note, capture updatedAt (t0), PATCH once so updatedAt advances (t1), then PATCH with expectedUpdatedAt=t0 → expect 409 with ApiError.code CONFLICT and assert a subsequent GET shows the value from the t1 write (not the stale body). 2. Add a case: PATCH with expectedUpdatedAt=current → 200, value updated. 3. Run; confirm the 409 case FAILS now (currently 200/overwrite). Paste failure tail in commit.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test:e2e -w packages/backend -- --testPathPattern notes   # expected: RED on the stale-PATCH 409 case</verify>
  <done>Cases exist and fail for the right reason; test-cases.md rows RED; commit `test(notes): RED optimistic-lock 409 on stale expectedUpdatedAt (M2-T01r)`.</done>
</task>

<task id="M2-T01" files="/Users/wow/wrk/side_proj/cddn/packages/backend/src/notes/dto/update-note.dto.ts, /Users/wow/wrk/side_proj/cddn/packages/backend/src/notes/notes.service.ts, /Users/wow/wrk/side_proj/cddn/packages/backend/src/notes/notes.controller.ts" skippable="false">
  <objective>PATCH /notes/:id accepts optional expectedUpdatedAt; when present and it does not match the stored updatedAt, throw 409 ConflictException (ApiError.code CONFLICT) and do not write.</objective>
  <context>R-04; design.md §群A; model opus (cross-layer contract + data-safety). preserve: WORKS-WELL #12 structured ApiError.code; existing PATCH success path (200) unchanged when expectedUpdatedAt absent or matching. makes M2-T01r GREEN.</context>
  <steps>1. Add `@IsOptional() @IsDateString() expectedUpdatedAt?: string` to UpdateNoteDto. 2. In notes.service.update, after the existing findOne (line ~159), if dto.expectedUpdatedAt is provided and `!== stored.updatedAt` (compare as ISO/ms), throw ConflictException({code:'CONFLICT', ...}); strip expectedUpdatedAt from the `$set` so it is never persisted. 3. Keep controller passthrough (no signature change needed beyond DTO). 4. Re-run M2-T01r to GREEN. 5. backend type-check + unit spec.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test:e2e -w packages/backend -- --testPathPattern notes && npm run test -w packages/backend -- --testPathPattern notes.service && npm run type-check -w packages/backend</verify>
  <done>M2-T01r GREEN; stale PATCH → 409, matching/absent → 200; commit `feat(notes): optimistic-lock via expectedUpdatedAt → 409 CONFLICT (M2-T01)`. HUMAN GATE (R-04 backend) before proceeding.</done>
</task>

---

## Plan-block B — R-04 frontend conflict state (opus) + R-01 tab restore

<task id="M2-T02r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/use-workbench-conflict.test.ts (NEW)" skippable="false">
  <objective>RED: assert that when autosave PATCH rejects with a 409 CONFLICT ApiError, saveStatus becomes 'conflict' (new fifth state) and pending edits are NOT silently discarded; and that the existing four states (saved/unsaved/saving/error) still behave on their paths.</objective>
  <context>R-04 FE scenario; assessment T3; evidence `use-workbench.ts:7` four-state enum, `:105/:161` PATCH sites. preserve: WORKS-WELL #3 four-state SaveStatus + #14 snapshot-clear in-flight protection. RED fails now ('conflict' does not exist).</context>
  <steps>1. Mock apiPatch to reject with an ApiError code CONFLICT; drive useWorkbench autosave; assert saveStatus === 'conflict'. 2. Add a characterization case pinning the four existing transitions (unsaved→saving→saved; error on generic reject) so the change is provably non-regressing. 3. Confirm the conflict case FAILS now.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-workbench-conflict.test   # expected: RED on the conflict case, four-state characterization also present</verify>
  <done>Test exists, fails for the right reason, four-state characterization included; test-cases.md rows RED; commit `test(workbench): RED conflict SaveStatus + 4-state characterization (M2-T02r)`.</done>
</task>

<task id="M2-T02" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/hooks/use-workbench.ts, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/workbench-header.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/messages/zh-Hant.json" skippable="false">
  <objective>Send expectedUpdatedAt on autosave/save PATCH; on a 409 CONFLICT response set SaveStatus to a new 'conflict' state that prompts the user to refresh, never silently overwriting.</objective>
  <context>R-04; design.md §群A; model opus. preserve: WW #3 four states (extend, don't break), #14 snapshot-clear, #12 ApiError.code. makes M2-T02r GREEN.</context>
  <steps>1. Extend `SaveStatus` type with `'conflict'`. 2. Include `expectedUpdatedAt: note.updatedAt` in the autosave and manual-save PATCH payloads (both `:105` and `:161` sites). 3. In the catch, branch on ApiError.code === 'CONFLICT' → setSaveStatus('conflict'); keep pending edits re-queued (do not wipe); other errors → 'error' as today. 4. Add a 'conflict' key/color to SAVE_STATUS_KEYS/SAVE_STATUS_COLORS in workbench-header ("另一視窗已更新,請重新整理", i18n). 5. Re-run M2-T02r to GREEN. 6. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-workbench-conflict.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M2-T02r GREEN; conflict prompts refresh, four states intact; commit `feat(workbench): conflict SaveStatus on 409, send expectedUpdatedAt (M2-T02)`. HUMAN GATE (R-04 frontend / full data-safety flow) before proceeding.</done>
</task>

<task id="M2-T03r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/side-panel-versions-tab.test.tsx (NEW)" skippable="false">
  <objective>RED: assert the Workbench side-panel renders a visible, clickable Versions tab and, when selected, shows the VersionTimeline panel.</objective>
  <context>R-01 [OQ-3 resolved restore]; assessment T1 evidence `side-panel.tsx:280-282` commented tab, `:319+` versions panel branch. RED fails now (tab commented out → not in the DOM).</context>
  <steps>1. Render SidePanel with a note that has ≥1 version (mock the versions hook); assert a tab labelled t('versions') is present and clickable. 2. Click it; assert the VersionTimeline panel content renders (not empty/absent). 3. Confirm it FAILS now (tab absent).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run side-panel-versions-tab.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED; commit `test(workbench): RED Versions tab visible + panel renders (M2-T03r)`.</done>
</task>

---

## Plan-block C — R-01 restore impl, R-02 confirm, R-03 trash

<task id="M2-T03" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/side-panel.tsx" skippable="false">
  <objective>Re-enable the Versions tab entry (currently commented at side-panel.tsx:280-282) so it appears in the tab list and wires to the existing VersionTimeline panel.</objective>
  <context>R-01; design.md §群B (接線非重寫). preserve: existing side-panel tab show/hide logic (audio/prompts flags) untouched; only uncomment the versions entry. makes M2-T03r GREEN.</context>
  <steps>1. Uncomment `{ id: 'versions', label: t('versions') }` in the TABS array (respect existing conditional/order). 2. Confirm the `activeTab === 'versions'` panel branch (already present) renders VersionTimeline. 3. Re-run M2-T03r to GREEN. 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run side-panel-versions-tab.test && npm run type-check -w packages/frontend</verify>
  <done>M2-T03r GREEN; Versions tab visible/operable; commit `feat(workbench): restore Versions tab entry (M2-T03)`. HUMAN GATE (R-01) before R-02.</done>
</task>

<task id="M2-T04r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/version-history/__tests__/version-restore-confirm.test.tsx (NEW)" skippable="false">
  <objective>RED: assert clicking "restore" on a version opens a danger-variant confirm dialog warning of overwrite, calls the restore handler only after confirm, and does nothing on cancel.</objective>
  <context>R-02 [OQ-3]; assessment T1 evidence `version-timeline.tsx:79-86` immediate restore. preserve: WORKS-WELL #2 ConfirmDialog variant=danger. RED fails now (restore fires immediately, no dialog).</context>
  <steps>1. Render VersionTimeline (or its restore container), select a version, click restore; assert a confirm dialog with overwrite warning appears and onRestoreVersion is NOT yet called. 2. Confirm → onRestoreVersion called once; Cancel → never called, no state change. 3. Confirm it FAILS now (handler called immediately).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run version-restore-confirm.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED; commit `test(version-history): RED restore requires danger confirm (M2-T04r)`.</done>
</task>

<task id="M2-T04" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/version-history/components/version-timeline.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/messages/zh-Hant.json" skippable="false">
  <objective>Gate version restore behind the existing danger-variant ConfirmDialog warning "將覆蓋目前未儲存的變更"; only confirm executes the restore.</objective>
  <context>R-02; design.md §群B. preserve: WW #2 reuse existing ConfirmDialog variant=danger (do not build a new dialog). makes M2-T04r GREEN.</context>
  <steps>1. Wrap the `onRestoreVersion(v.version)` call (`:82`) so it first opens ConfirmDialog(variant=danger) with the overwrite-warning copy (i18n key). 2. On confirm → call onRestoreVersion; on cancel → no-op. 3. Add the warning i18n key to en.json + zh-Hant.json. 4. Re-run M2-T04r to GREEN. 5. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run version-restore-confirm.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M2-T04r GREEN; restore requires danger confirm; commit `feat(version-history): danger confirm before version restore (M2-T04)`. HUMAN GATE (R-02) before R-03.</done>
</task>

<task id="M2-T05r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/__tests__/trash-bin.test.tsx (NEW)" skippable="false">
  <objective>RED: assert Dashboard exposes a discoverable trash entry listing soft-deleted notes each with a Restore action that calls restoreNote; and that deleting a note shows an undo toast whose action calls restoreNote.</objective>
  <context>R-03 both scenarios; assessment T2 evidence backend `GET /notes/trash`+`POST /:id/restore` ready, `dashboard-view.tsx` zero entry, `use-notes.ts` restoreNote unexposed. preserve: WW #12 ApiError.code. RED fails now (no trash UI, restoreNote not surfaced).</context>
  <steps>1. Mock GET /notes/trash + restoreNote; render Dashboard; open the trash entry; assert deleted notes list with Restore buttons; click Restore → restoreNote called with the id. 2. Assert delete flow renders a toast "已移至回收站 · 復原" whose action triggers restoreNote. 3. Confirm it FAILS now.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run trash-bin.test   # expected: RED</verify>
  <done>Tests exist, fail for the right reason; test-cases.md rows RED; commit `test(dashboard): RED trash bin + undo toast restore (M2-T05r)`.</done>
</task>

<task id="M2-T05" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/components/dashboard-view.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/hooks/use-notes.ts, /Users/wow/wrk/side_proj/cddn/packages/frontend/messages/zh-Hant.json" skippable="false">
  <objective>Add a discoverable Dashboard trash entry (drawer/section/route) listing soft-deleted notes with Restore, plus an undo toast after delete — all wired to the existing backend trash/restore endpoints.</objective>
  <context>R-03; design.md §群C (純既有 API 接線, zero backend change). preserve: WW #12 ApiError.code. makes M2-T05r GREEN. Backend untouched (endpoints exist).</context>
  <steps>1. Surface restoreNote (and a trash-list fetch of GET /notes/trash) from use-notes. 2. Add a Dashboard trash entry (button opening a drawer/section) listing trashed notes with a Restore action → restoreNote → note returns to the normal list. 3. After a delete, show a toast with a 復原 action calling restoreNote (i18n keys). 4. Re-run M2-T05r to GREEN. 5. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run trash-bin.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M2-T05r GREEN; trash discoverable + undo toast works; commit `feat(dashboard): trash bin entry + delete undo toast (M2-T05)`. HUMAN GATE (R-03) → M2 complete → GATE M2.</done>
</task>

---
## Task order + dependency reason (one line each)
- M2-T01r → M2-T01: RED before GREEN; backend 409 is the contract everything else in R-04 depends on (do backend first).
- M2-T02r → M2-T02: FE conflict state depends on the backend 409 existing (T01 done) to be meaningfully verifiable end-to-end.
- M2-T03r → M2-T03: RED before GREEN; independent of R-04 (Versions tab restore).
- M2-T04r → M2-T04: restore-confirm depends on the tab being restored (T03) so the restore action is reachable.
- M2-T05r → M2-T05: RED before GREEN; independent (trash), placed last as the largest core-UX build.
- Per-requirement human gates fall after T01 (R-04 BE), T02 (R-04 FE), T03 (R-01), T04 (R-02), T05 (R-03).
