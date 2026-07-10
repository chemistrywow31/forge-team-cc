# M3: cddn-ux-optimization — Performance engineering
Reqs: R-05 R-07 R-08 R-10 R-11 R-19 R-20 | Wave: 1 | Overnight-safe: partial (perf SLA at UAT)
Commit repo: `/Users/wow/wrk/side_proj/cddn` (its own git). Commit format `{type}({scope}): {summary} (M3-T##)`.
Gate rhythm: human gate at end incl. **perf UAT measurement** (search <300ms, first-paint <3s, rebuild <500ms are [oracle: UAT], NOT unit-asserted — D-16/EC-3). Depends on: M2 complete + GATE M2. OQ-2 RESOLVED → R-10 stays here.

> Segmented into Plan-blocks A/B/C/D, each ≤3 tasks and independently ≤50% implementer budget. Frontend/backend split (R-08 is one FE decouple task + one BE cache task — never merged). Danger-zone files (profile-settings 603, workbench-layout 428, versioning 318) each get a characterization-RED task FIRST. Structural changes are unit/e2e-verified; quantitative SLAs are UAT-measured and MUST NOT be faked as unit assertions.

---

## Plan-block A — search text index + first-load parallelization (BE + FE)

<task id="M3-T01r" files="/Users/wow/wrk/side_proj/cddn/packages/backend/test/notes.e2e-spec.ts" skippable="false">
  <objective>RED: assert the notes search query uses a title text index / $text operator (verifiable via the query path or explain) rather than a $regex full scan.</objective>
  <context>R-05 structural scenario; assessment T4 evidence `notes.service.ts:63` $regex, `note.schema.ts` no text index. The <300ms SLA is [oracle: UAT], NOT asserted here. RED fails now ($regex, no text index).</context>
  <steps>1. Add an e2e case that creates notes and searches; assert results are correct AND that the code path is the text-index path — assert via `noteModel.collection.indexes()` containing a text index on title, plus a search that a $text query satisfies (e.g. word-boundary match a $regex-substring would differ on), so the assertion binds to $text not $regex. 2. Do NOT add any latency/<300ms assertion. 3. Confirm the index-presence assertion FAILS now.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test:e2e -w packages/backend -- --testPathPattern notes   # expected: RED on the text-index-present assertion</verify>
  <done>Case exists, fails for the right reason, no faked latency assertion; test-cases.md row RED (+ a SKIP row for the <300ms SLA marked "expires at UAT"); commit `test(notes): RED title text-index + $text search (M3-T01r)`.</done>
</task>

<task id="M3-T01" files="/Users/wow/wrk/side_proj/cddn/packages/backend/src/notes/schemas/note.schema.ts, /Users/wow/wrk/side_proj/cddn/packages/backend/src/notes/notes.service.ts" skippable="false">
  <objective>Add a MongoDB text index on Note.title and switch findAll search from $regex to a $text query.</objective>
  <context>R-05; design.md §群D. preserve: WW #5 do not touch the existing compound indexes; keep the five existing indexes intact and add the text index alongside. makes M3-T01r GREEN.</context>
  <steps>1. Add `NoteSchema.index({ title: 'text' }, { name: 'idx_notes_title_text' })` without removing existing indexes. 2. In findAll, replace the `$or: [{ title: { $regex ... }}]` block with a `$text: { $search: query.search }` filter (keep owner/deletedAt/type/tags filters). 3. Re-run M3-T01r to GREEN. 4. backend type-check + unit spec. 5. Note in commit body: <300ms is UAT-measured against 1000 docs.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test:e2e -w packages/backend -- --testPathPattern notes && npm run test -w packages/backend -- --testPathPattern notes.service && npm run type-check -w packages/backend</verify>
  <done>M3-T01r GREEN; text index present, search uses $text, existing indexes intact; commit `perf(notes): title text-index + $text search (M3-T01)`.</done>
</task>

<task id="M3-T02r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/workbench-parallel-load.test.tsx (NEW)" skippable="false">
  <objective>RED: assert Workbench first-load requests the note and the divinationProfile in parallel (both fetches dispatched before either resolves) rather than a serial note→profile chain.</objective>
  <context>R-07 structural scenario; assessment T5 evidence `workbench-layout.tsx:168` serial. The <3s first-paint SLA is [oracle: UAT]. preserve: WW #4 Konva dynamic import/memo. RED fails now (serial: second fetch only after first resolves).</context>
  <steps>1. Mock both fetches with deferred promises; render the workbench loader; assert BOTH fetch mocks were called before resolving either (parallel dispatch), not the profile-after-note ordering. 2. No timing/<3s assertion. 3. Confirm it FAILS now.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run workbench-parallel-load.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED (+ SKIP row for <3s SLA, expires at UAT); commit `test(workbench): RED parallel note+profile first-load (M3-T02r)`.</done>
</task>

---

## Plan-block B — first-load impl + R-08 FE autosave/version decouple + BE cache

<task id="M3-T02" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/workbench-layout.tsx" skippable="false">
  <objective>Fetch the note and divinationProfile in parallel (Promise.all) on first load, removing the serial waterfall.</objective>
  <context>R-07; design.md §群D `Promise.all([fetchNote, fetchMe])`. NOTE: workbench-layout.tsx is a 428-line danger zone — its characterization is covered by M3-T08r (tab/mount) and M3-T02r (load order); keep the diff minimal to the fetch-orchestration lines. preserve: WW #4 Konva pattern. makes M3-T02r GREEN.</context>
  <steps>1. Replace the serial note→targetUser(divinationProfile) chain (`:168` region) with a parallel Promise.all (or adopt a backend-embed response if M3 later adds it — here do the frontend Promise.all). 2. Preserve loading/error handling and the Konva dynamic import. 3. Re-run M3-T02r to GREEN. 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run workbench-parallel-load.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M3-T02r GREEN; parallel first-load; commit `perf(workbench): parallelize note+profile first-load (M3-T02)`.</done>
</task>

<task id="M3-T03r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/use-workbench-version-decouple.test.ts (NEW)" skippable="false">
  <objective>RED: assert autosave PATCH no longer fires a version-commit POST one-for-one on every save (decoupled — e.g. only every Nth save or none inline), while a normal save still succeeds.</objective>
  <context>R-08 (autosave/version decouple half); assessment T14/T5 evidence `use-workbench.ts:112` (autosave→POST version each time). preserve: version history semantics — the §8 every-20-version snapshot policy stays intact (enforced by M3-T04r backend). RED fails now (POST version fires every save).</context>
  <steps>1. Mock apiPatch + apiPost; drive several autosaves; assert the version-POST count is decoupled from the save count (per the chosen policy — e.g. 0 inline if moved server-side, or 1-per-N), not 1:1. 2. Assert saves still succeed. 3. Confirm it FAILS now (1:1 coupling).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-workbench-version-decouple.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED; commit `test(workbench): RED autosave/version-commit decoupling (M3-T03r)`.</done>
</task>

<task id="M3-T03" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/hooks/use-workbench.ts" skippable="false">
  <objective>Decouple version-commit from every autosave in the frontend (drop the per-save version POST or throttle it to every Nth save), keeping save behavior intact.</objective>
  <context>R-08; design.md §群D (打斷 use-workbench.ts:112 雙請求耦合). preserve: WW #3 SaveStatus + #14 snapshot-clear + the M2 conflict state (do not regress R-04). makes M3-T03r GREEN. Backend snapshot policy handled in M3-T04.</context>
  <steps>1. Remove/throttle the `apiPost('/notes/:id/versions', {message:'Auto-save'})` call after autosave (`:112`) and the manual-save one (`:167`) per the decouple policy chosen with the backend (M3-T04). 2. Do not change the PATCH/expectedUpdatedAt/conflict logic from M2. 3. Re-run M3-T03r AND the M2 conflict test to GREEN (no regression). 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-workbench-version-decouple.test use-workbench-conflict.test && npm run type-check -w packages/frontend</verify>
  <done>M3-T03r GREEN, M2 conflict test still GREEN; commit `perf(workbench): decouple version-commit from per-save autosave (M3-T03)`.</done>
</task>

---

## Plan-block C — R-08 BE (versioning danger zone) + configTree cache

<task id="M3-T04r" files="/Users/wow/wrk/side_proj/cddn/packages/backend/src/versioning/versioning.service.spec.ts, /Users/wow/wrk/side_proj/cddn/packages/backend/src/config-items/config-items.service.spec.ts (NEW)" skippable="false">
  <objective>Characterization RED for the versioning danger zone: pin the current version-sequence + reconstruct behavior (incl. §8 every-20-version snapshot cadence) BEFORE any decouple/shared-snapshot change; plus a RED for config-items TTL caching behavior.</objective>
  <context>R-08 (BE half); danger zone `versioning.service.ts` 318 lines (line 178 parallel fetch); assessment T14 evidence `versioning.service.ts:248-288`, `config-items.service.ts:54-66` 3-query. preserve: WW #5 version compound index; §8 snapshot cadence. RED: the config-cache case fails now (no cache); the versioning characterization pins current output so the later change is provably non-regressing.</context>
  <steps>1. In versioning.service.spec.ts add characterization tests locking: compareVersions/reconstruct output for a known patch chain, and the snapshot-every-20-versions behavior (assert a snapshot version is created at the cadence). 2. In a new config-items.service.spec.ts assert the intended cache behavior (repeated tree fetch within TTL hits cache / issues fewer queries) — fails now. 3. Run; versioning characterization should PASS (pins current), config-cache case FAILS. Paste tails.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/backend -- --testPathPattern "versioning.service|config-items.service"   # expected: config-cache RED; versioning characterization GREEN (baseline lock)</verify>
  <done>Characterization + cache-RED exist; test-cases.md rows recorded (versioning=GREEN baseline, config-cache=RED); commit `test(versioning,config): characterize version cadence + RED config TTL cache (M3-T04r)`.</done>
</task>

<task id="M3-T04" files="/Users/wow/wrk/side_proj/cddn/packages/backend/src/config-items/config-items.service.ts, /Users/wow/wrk/side_proj/cddn/packages/backend/src/versioning/versioning.service.ts" skippable="false">
  <objective>Add a TTL cache to the config-items tree query and share the snapshot query in compareVersions (two reconstructs reuse one snapshot fetch), without altering version cadence or the compound index.</objective>
  <context>R-08; design.md §群D + T14 (共享 snapshot query 合併). DANGER ZONE: versioning.service.ts — change is guarded by M3-T04r characterization (must stay GREEN). preserve: WW #5 compound index; §8 every-20-version snapshot cadence unchanged. makes the config-cache RED GREEN. <500ms rebuild is [oracle: UAT].</context>
  <steps>1. Add a short TTL (~60s) in-memory cache to config-items tree build (`:54-66`), keyed appropriately. 2. In versioning compareVersions, fetch the shared base snapshot once and reuse across the two reconstructs (`:248-288`) — do NOT change which snapshot/cadence is used. 3. Re-run M3-T04r: config-cache → GREEN, versioning characterization → still GREEN (no cadence change). 4. backend type-check. 5. Commit body: <500ms deep-rebuild is UAT-measured.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/backend -- --testPathPattern "versioning.service|config-items.service" && npm run test:e2e -w packages/backend -- --testPathPattern versioning && npm run type-check -w packages/backend</verify>
  <done>Config-cache GREEN, versioning characterization still GREEN, e2e version suite green; commit `perf(config,versioning): TTL config cache + shared snapshot query (M3-T04)`.</done>
</task>

<task id="M3-T05r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/settings/__tests__/profile-settings-error-display.test.tsx (NEW), /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/workbench-header-note-type.test.tsx (NEW)" skippable="false">
  <objective>Characterization RED for the profile-settings danger zone (603 lines): pin the current error-message rendering/behavior; plus assert the note-type badge + settings error colors resolve from theme tokens (not hardcoded bg-blue-500/bg-red-100).</objective>
  <context>R-19; danger zone `profile-settings.tsx` 603 lines untested; assessment T8 evidence `workbench-header.tsx:89-91` (bg-blue/amber), `profile-settings.tsx:16,212,385` (bg-red-100). preserve: WW #1 three-theme token trunk (add tokens only), #17 form role=alert. RED: the token-source assertions fail now (hardcoded colors); the profile characterization pins current render.</context>
  <steps>1. In profile-settings characterization: render the component, trigger an error state, assert the error text + role=alert are present (pins current observable behavior for a non-regressing change). 2. In workbench-header-note-type: assert the badge element uses a semantic token class/variable (e.g. `--note-type-*`) not `bg-blue-500`/`bg-amber-500`; fails now. 3. Run; profile characterization GREEN baseline, token assertions RED.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run profile-settings-error-display.test workbench-header-note-type.test   # expected: token assertions RED; profile characterization GREEN</verify>
  <done>Characterization + token-RED exist; test-cases.md rows recorded; commit `test(settings,workbench): characterize profile errors + RED semantic color tokens (M3-T05r)`.</done>
</task>

---

## Plan-block D — R-19 token impl, R-20 redirect/tab, R-10 ASR store, R-11 ASR tab/mobile

<task id="M3-T05" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/app/globals.css, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/workbench-header.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/settings/components/profile-settings.tsx" skippable="false">
  <objective>Introduce semantic color tokens (--note-type-* / reuse --danger) and replace the hardcoded note-type badge + settings error colors so dark/mystic contrast is controlled.</objective>
  <context>R-19; design.md §群F. DANGER ZONE: profile-settings.tsx — guarded by M3-T05r characterization (must stay GREEN). preserve: WW #1 add tokens only, do not touch the three-theme trunk; #17 keep role=alert. makes M3-T05r token assertions GREEN.</context>
  <steps>1. Add `--note-type-single-{bg,text,ring}` / `--note-type-destiny-*` (and confirm --danger family) to each theme block in globals.css. 2. In workbench-header replace `bg-blue-500/15…`/`bg-amber-500/15…` with the token classes. 3. In profile-settings replace `bg-red-100 text-red-700` error colors with the --danger token classes (minimal diff; keep role=alert markup). 4. Re-run M3-T05r: token assertions GREEN, profile characterization still GREEN. 5. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run profile-settings-error-display.test workbench-header-note-type.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>Token assertions GREEN, characterization intact; commit `feat(theme): semantic note-type + danger color tokens (M3-T05)`.</done>
</task>

<task id="M3-T06r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/auth/__tests__/auth-redirect.test.tsx (NEW)" skippable="false">
  <objective>RED: assert that an unauthenticated deep-link to /workbench/{id}, after login, redirects back to that URL (not /dashboard); and that a flag-disabled side tab shows a disabled/explained state rather than vanishing.</objective>
  <context>R-20 both scenarios; assessment T13 evidence `auth-guard.tsx:24`/`login-form.tsx:32` (always dashboard), `side-panel.tsx:185,278-285` (tab disappears on flag off). RED fails now (always dashboard; tab vanishes).</context>
  <steps>1. Simulate AuthGuard capturing a redirect target and login success → assert navigation goes to the captured URL. 2. Render side-panel with a flag off → assert the tab renders disabled/with explanation, not removed. 3. Confirm both FAIL now.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run auth-redirect.test   # expected: RED</verify>
  <done>Tests exist, fail for the right reason; test-cases.md rows RED; commit `test(auth): RED login redirect-to-target + flag tab disabled (M3-T06r)`.</done>
</task>

<task id="M3-T06" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/auth/lib/auth-guard.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/auth/components/login-form.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/side-panel.tsx" skippable="false">
  <objective>AuthGuard records the original target URL (redirect query) and login returns there; flag-disabled side tabs render a disabled/explained state instead of disappearing.</objective>
  <context>R-20; design.md §群F. preserve: existing auth flow for the no-target case (still → dashboard when no redirect). makes M3-T06r GREEN. NOTE: side-panel also edited in M2-T03 — this is a separate later commit; re-read before editing.</context>
  <steps>1. In auth-guard capture the attempted path into a redirect query on bounce to login. 2. In login-form, on success navigate to the redirect target if present else dashboard. 3. In side-panel, render flag-off tabs as disabled (with title/explanation) rather than filtering them out. 4. Re-run M3-T06r to GREEN. 5. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run auth-redirect.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M3-T06r GREEN; deep-link returns to target, flag tabs disabled-not-gone; commit `feat(auth): login redirect-to-target + disabled flag tabs (M3-T06)`.</done>
</task>

<task id="M3-T07r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/asr/__tests__/use-transcription-instance.test.ts (NEW)" skippable="false">
  <objective>RED: assert two useTranscription consumers (different notes) maintain independent transcription/connection state — one producing captions does not leak into the other.</objective>
  <context>R-10 [OQ-2 resolved: stays M3]; assessment T7 evidence `use-transcription.ts:26` module-level singleton. RED fails now (shared singleton leaks across instances).</context>
  <steps>1. Render two useTranscription instances (distinct noteIds); push a transcript into instance A; assert instance B's transcript/connectionState is unaffected. 2. Confirm it FAILS now (shared module state leaks).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-transcription-instance.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED; commit `test(asr): RED per-instance transcription isolation (M3-T07r)`.</done>
</task>

<task id="M3-T07" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/asr/hooks/use-transcription.ts" skippable="false">
  <objective>Convert the ASR transcription store from a module-level singleton to per-instance state so multiple Workbench tabs don't share/leak transcription.</objective>
  <context>R-10; design.md §群E (useRef/useState or noteId-keyed Map). preserve: existing connection lifecycle + progressive transcript behavior. makes M3-T07r GREEN.</context>
  <steps>1. Replace the module-level singleton (`:26`) with per-hook-instance state (useRef/useState, or a noteId-keyed Map scoped inside the hook). 2. Keep the AudioWorklet/connection logic and public API identical. 3. Re-run M3-T07r to GREEN. 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-transcription-instance.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M3-T07r GREEN; instances isolated; commit `fix(asr): per-instance transcription store (M3-T07)`.</done>
</task>

<task id="M3-T08r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/__tests__/side-panel-recording-persist.test.tsx (NEW)" skippable="false">
  <objective>Characterization + RED for the workbench-layout/side-panel danger zone: pin current tab-switch mount behavior, then assert that switching side tabs while recording does NOT unmount/stop recording, and that mobile retains a visible save-status indicator.</objective>
  <context>R-11 [OQ-2: mobile save-status kept P2]; danger zone `workbench-layout.tsx` 428 lines; assessment T7 evidence `side-panel.tsx:311-370` (tab switch unmounts RecordingPanel), `workbench-header.tsx:146` (mobile save status hidden `lg:inline`). RED fails now (switch unmounts recording; mobile hides status).</context>
  <steps>1. Characterization: render side-panel, assert current tab-switch renders the expected panels (baseline lock). 2. RED: start recording, switch to Prompts tab and back, assert recording state persisted (panel hidden-not-unmounted, or state lifted) — fails now. 3. RED: assert a save-status indicator is present at mobile widths — fails now (`hidden lg:inline`). 4. Run; confirm the two RED assertions fail.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run side-panel-recording-persist.test   # expected: RED on persist + mobile-status</verify>
  <done>Characterization + RED exist; test-cases.md rows recorded; commit `test(workbench): characterize tab-switch + RED recording-persist & mobile save-status (M3-T08r)`.</done>
</task>

<task id="M3-T08" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/side-panel.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/workbench/components/workbench-header.tsx" skippable="false">
  <objective>Keep recording alive across side-tab switches (hide rather than unmount RecordingPanel, or lift recording state) and keep a visible save-status indicator on mobile.</objective>
  <context>R-11; design.md §群E. DANGER ZONE: side-panel + workbench-header — guarded by M3-T08r characterization (stays GREEN). preserve: WW #3 SaveStatus (incl. R-04 conflict); do not regress M2-T03 versions tab. makes M3-T08r RED assertions GREEN. NOTE: both files touched earlier (M2-T03, M3-T05/T06) — re-read before editing.</context>
  <steps>1. Change the ASR tab content from unmount-on-switch to hidden-on-switch (CSS/keep-mounted) OR lift recording state to the workbench layer so tab changes don't tear it down. 2. In workbench-header, show a save-status indicator at mobile widths (remove the `hidden lg:inline` gating for a compact indicator). 3. Re-run M3-T08r + the M2 versions-tab and conflict tests to GREEN (no regression). 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run side-panel-recording-persist.test side-panel-versions-tab.test use-workbench-conflict.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M3-T08r GREEN, M2 tests still GREEN; recording persists across tabs, mobile save status visible; commit `feat(workbench): persist recording across tabs + mobile save status (M3-T08)`. → GATE M3 (perf UAT).</done>
</task>

---
## Task order + dependency reason (one line each)
- M3-T01r → M3-T01: RED before GREEN (search text index); backend-independent, first.
- M3-T02r → M3-T02: RED before GREEN (parallel first-load); frontend, independent.
- M3-T03r → M3-T03: FE version decouple; depends on nothing new but must keep M2 conflict green.
- M3-T04r → M3-T04: BE cache + shared snapshot; danger-zone versioning characterized first; paired with T03's decouple policy (do T03/T04 as a matched FE/BE pair, backend after so cadence stays authoritative).
- M3-T05r → M3-T05: token-ization; profile-settings danger zone characterized first.
- M3-T06r → M3-T06: login redirect + flag tab; independent.
- M3-T07r → M3-T07: ASR per-instance; independent.
- M3-T08r → M3-T08: ASR tab-persist + mobile status; workbench-layout/side-panel danger zone characterized first; placed last as it re-touches files edited by M2-T03/M3-T05/M3-T06 (re-read mandatory).
