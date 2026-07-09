# Test Cases: cddn-ux-optimization

## GAPS
<!-- Verified: all M1 req-ids (R-06, R-09, R-12, R-17, R-18, R-21) are listed below.
     R-17 and R-18 carry no Vitest cases — their external oracle is curl/build
     per the plan (infra tasks, Plan-block A). This is intentional per plan §Plan-block A.
     R-06, R-09, R-21 cases are seeded RED by their respective T##r tasks (not yet written).
     Only R-12 rows are authored in this session (M1-T03r). -->
<!-- R-06: covered by TC-R06-01 below -->
<!-- R-09: covered by TC-R09-01 and TC-R09-02 below -->
- R-17: infra-only; oracle = curl Content-Encoding + nginx -t (no Vitest case; UAT gate)
- R-18: infra-only; oracle = build HEAD link + docker compose config (no Vitest case; UAT gate)
<!-- R-21: covered by TC-R21-01 and TC-R21-02 below (GREEN characterization — already gated) -->

## Registry
| TC | Req | Scenario | Test (file::name) | Status |
|----|-----|----------|--------------------|--------|
| TC-R12-01 | R-12 | VersionTimeline heading renders "版本歷史" not hardcoded "Version History" (line 35) | `src/features/version-history/__tests__/version-timeline.test.tsx::TC-R12-01: renders zh-Hant heading "版本歷史" not English "Version History"` | RED — Unable to find text "版本歷史"; found "Version History" |
| TC-R12-02 | R-12 | VersionTimeline empty state renders "尚無版本。" not "No versions yet." (line 41) | `src/features/version-history/__tests__/version-timeline.test.tsx::TC-R12-02: renders zh-Hant empty state "尚無版本。" not "No versions yet."` | RED — Unable to find text "尚無版本。"; found "No versions yet." |
| TC-R12-03 | R-12 | VersionTimeline restore button renders "還原此版本" not "Restore this version" (line 84) | `src/features/version-history/__tests__/version-timeline.test.tsx::TC-R12-03: renders zh-Hant restore button "還原此版本" not "Restore this version"` | RED — button with name "還原此版本" not found; found "Restore this version" |
| TC-R12-04 | R-12 | RecordingPanel idle state must not expose raw English "idle" as visible text (line 168) | `src/features/asr/__tests__/recording-panel.test.tsx::TC-R12-04: does not expose raw English "idle" as visible text in idle state` | RED — expected document not to contain span>idle</span>; found it |
| TC-R12-05 | R-12 | RecordingPanel status span in idle state must contain CJK characters, not bare ASCII (line 167-169) | `src/features/asr/__tests__/recording-panel.test.tsx::TC-R12-05: status label span must not contain any bare ASCII-only RecordingState value` | RED — AssertionError: expected 'idle' to match /[一-鿿]/ |
| TC-R06-01 | R-06 | Typing 5 chars rapidly (10ms apart, within 300ms window) then advancing 300ms fires exactly 1 apiFetch with final query and 0 before window elapses | `src/features/dashboard/__tests__/dashboard-search-debounce.test.tsx::TC-R06-01: typing 5 characters rapidly (10ms apart) then waiting 300ms fires exactly one fetch with the final query` | GREEN — SearchBar debounceMs=300 pre-existing (search-bar.tsx:9,17,37); R-06 already implemented |
| TC-R09-01 | R-09 | Stalled SSE stream (hangs forever) → after ~30s fake-timer advance: sending=false and error is non-null (retryable message) | `src/features/prompts/__tests__/use-chat-abort.test.ts::TC-R09-01: stalled SSE stream → error state and sending cleared after ~30s` | RED — AssertionError: expected true to be false (sending stays true; no AbortController/timeout in use-chat.ts:80) |
| TC-R09-02 | R-09 | Normal SSE chunk flow: user_message → chunk×2 → done → placeholder replaced by final message, sending=false, error=null (WORKS-WELL #11 guard) | `src/features/prompts/__tests__/use-chat-abort.test.ts::TC-R09-02: normal chunk flow renders placeholder then appends then finalizes` | GREEN — characterization guard; passes now, must stay GREEN after M1-T05 |
| TC-R21-01 | R-21 | numerology-test nav link absent for role=user (non-master) | `src/components/layout/__tests__/numerology-nav-visibility.test.tsx::TC-R21-01: numerology-test nav link is NOT rendered for a non-master (role=user)` | GREEN — already gated: app-shell.tsx:169 minRole:'master' + visibleNavItems filter L210-217; M1-T06 done-noop |
| TC-R21-02 | R-21 | numerology-test nav link present for role=master | `src/components/layout/__tests__/numerology-nav-visibility.test.tsx::TC-R21-02: numerology-test nav link IS rendered for a master user (role=master)` | GREEN — same gate; characterization locks regression |
| TC-R12-06 | R-12 | RichTextEditor toolbar must not render hardcoded English "Text" section label (line 113) | `src/features/notes/__tests__/rich-text-editor.test.tsx::TC-R12-06: toolbar does not contain the literal text "Text" as a section label` | RED — expected document not to contain `<span>Text</span>`; found it |
| TC-R12-07 | R-12 | RichTextEditor toolbar must not render hardcoded English "Highlight" section label (line 133) | `src/features/notes/__tests__/rich-text-editor.test.tsx::TC-R12-07: toolbar does not contain the literal text "Highlight" as a section label` | RED — expected document not to contain `<span>Highlight</span>`; found it |
| TC-R12-08 | R-12 | VersionTimeline audio badge must not render hardcoded English "audio" when version has audioMeta (line 71) | `src/features/version-history/__tests__/version-timeline.test.tsx::TC-R12-08: version with audioMeta must NOT render the hardcoded English word "audio"` | RED — expected document not to contain `<span>audio</span>`; found it |
| TC-R12-09 | R-12 | RecordingPanel idle state must NOT render "已停止" — idle and stopped are distinct semantics (line 174) | `src/features/asr/__tests__/recording-panel.test.tsx::TC-R12-09: idle state must NOT render "已停止" — idle and stopped are distinct semantics` | RED — expected document not to contain element showing "已停止"; found it |
| TC-R04-01 | R-04 | PATCH with stale expectedUpdatedAt returns 409 CONFLICT; subsequent GET shows t1 value (stale NOT persisted) | `packages/backend/test/notes.e2e-spec.ts::TC-R04-01: PATCH with stale expectedUpdatedAt returns 409 CONFLICT and does NOT mutate the note` | RED — expected 409 "Conflict", got 200 "OK" (no optimistic-lock in service; stale PATCH overwrites) |
| TC-R04-02 | R-04 | PATCH with current (matching) expectedUpdatedAt returns 200 and updates value | `packages/backend/test/notes.e2e-spec.ts::TC-R04-02: PATCH with current expectedUpdatedAt returns 200 and updates the note` | GREEN — 200 path already works; characterization lock |
