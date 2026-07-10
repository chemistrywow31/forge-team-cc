# notes-review-r1..r4 — post-ship 4-lens 審查原始報告(verbatim)

> Persisted verbatim by conductor per dispatch-hygiene.md. All 4 lenses = code-reviewer agent,
> READ-ONLY, cddn @ cde03b8. Dispatched 2026-07-10.

---
## R1 — 跨里程碑正確性/回歸(model opus, agentId a57dc73e0837665f9)

VERDICT: NEEDS_WORK (2 verified a11y defects; all state-interaction concerns clean)
Reviewed 5 high-churn files at HEAD cde03b8; ran workbench/auth/version suites (71 pass) + 2 custom interaction probes.

R1-F1 [MEDIUM][new regression] side-panel.tsx:351 — 4 of 5 tabs have dangling aria-controls. VERIFIED by probe: only the active tab's <div role=tabpanel> is in the DOM; versions/prompts/config/sharing tabs each point aria-controls at a panel id that isn't rendered. APG requires a tab's aria-controls to reference its live panel. Fix: only emit aria-controls on the active tab, OR keep all panels mounted (hidden) like the ASR keep-mount.

R1-F2 [MEDIUM][new regression] side-panel.tsx:343 — tablist mislabeled aria-label={t('asr')}. VERIFIED: accessible name of the whole tab group = "語音辨識" (ASR), so SR announces "語音辨識 tablist". Fix: use a tablist-scoped key, not the ASR tab label.

CLEAN (verified): decouple↔conflict correct (patchCalls=5, versionPosts=0); noteUpdatedAtRef advances only via applySaveAck on success, retry re-sends stale expectedUpdatedAt (proper lock); keep-mount ASR display:none removes from tab order+AT tree; default tab always enabled; mobile save-status all 5 SaveStatus keyed incl conflict→bg-[var(--warning)]; version-timeline two passes cohere; login-form redirect guard sound + M4 a11y interplay clean.

---
## R2 — 安全(model sonnet, agentId a8f6709a4d720a255)

VERDICT: NEEDS_WORK

R2-F1 [med] $text search — no length bound on query.search. list-notes-query.dto.ts:8 has only @IsString(), no @MaxLength. notes.service.ts:68 writes filter['$text']={$search: query.search} verbatim. Exploit: authed user sends search=<100KB> → DoS (no injection: MongoDB ignores $ operators inside $search). Fix: add @MaxLength(200) (consistent with create-note.dto.ts:17 title cap). Verify: DTO unit test >200 chars → 400.

R2-F2 [low] Open-redirect guard passes '/ /evil.com' and '/\tevil.com'. login-form.tsx:15-23 doesn't strip/reject leading whitespace/control chars. LOW because value flows only into router.replace() (pushState, can't cross origin); window.location never used (confirmed). Residual: future refactor to window.location.href silently fails. Fix: add `if (/[\s\x00-\x1f]/.test(target)) return false;` after backslash check.

CLEAN (verified): open-redirect //,backslash,%5C,absolute,https:/ all blocked; source=useSearchParams (query only), dest=router.replace only. Optimistic-lock: {expectedUpdatedAt,...changes} destructure keeps token out of $set; @IsDateString rejects non-dates; epoch-ms normalisation. $text operator-injection safe ($search is free-text, $where separate). i18n/live-region: zero dangerouslySetInnerHTML; transcript {seg.text} + error err.message are React text nodes (same-site). config-items TTL cache: singleton private treeCache, global admin data, RolesGuard @Roles('user'), no per-user data under shared key.

---
## R3 — 前端執行期(model sonnet, agentId ad5eaab59d57ff0ce)

VERDICT: SHIP

R3-F3 [med] use-transcription.ts:128-132 — unmount calls close() but does NOT null ws.onclose/onmessage/onerror → after close(), onclose fires async → setConnectionState on unmounted (React18 no-op); in-transit onmessage → addFinalSegment/setPartialText on dead component. No crash/data-loss but unnecessary. Fix: call disconnect() (line 61-69 already nulls wsRef+handlers) from unmount cleanup instead of inlining close().

R3-F4 [low] use-workbench.ts:51 — autoSaveCountRef never reset on noteId change; note B inherits note A's counter → version-commit threshold may fire on B's first autosave. POST targets correct noteId; server 409 handles worst case. Fix: reset autoSaveCountRef.current=0 in [noteId,fetchTick] fetch effect (line 93).

R3-F5 [low] use-target-user.ts:89 — profile-fetch effect has no cleanup; uncancelled fetch + setState-after-unmount on navigation (React18 no-op). requestSeqRef discards stale on same-instance changes. Fix: add cancelled flag + return cleanup, gate on !cancelled && isCurrentRequest().

R3-F2 [low/mechanical] use-chat.ts:94 — abort listener not removed on clean completion; GC collects controller+signal+listener as a unit. Style only.

CLEAN (verified): use-chat unmount-abort (sending gone with component, no stuck); api-stream reader.releaseLock in finally on abort; noteUpdatedAtRef stale window (server 409 mitigates); modal focus trap symmetrical add/remove + document.contains guard.

---
## R4 — 後端 + CJK $text 假說(model sonnet, agentId aab0c490f61044815)

VERDICT: NEEDS_WORK

R4-F1 [high] CJK substring search BROKEN — PROVEN.
note.schema.ts:78 `index({title:'text'})` no default_language/language_override → MongoDB defaults "english" analyzer, tokenises by whitespace. CJK title "王小明流年運勢" has zero whitespace → whole string one token. $text:{$search:"流年"} looks for token "流年" which doesn't exist.
Empirical repro (mongodb-memory-server):
```
$text "流年" hits: 0  (broken)
$regex "流年" hits: 1  (works)
$text full-string "王小明流年運勢" hits: 1
VERDICT: PROVEN — $text BREAKS CJK substring search
```
Old $regex (pre-M3 notes.service.ts:65-66) DID substring-match this doc. Replacement unconditionally loses CJK search for all zh-Hant-title users.
Fix (pragmatic single-VM): hybrid — $text for pure ASCII/Latin, $regex fallback when CJK codepoints present (/[㐀-鿿豈-﫿]/). Index stays for ASCII path. Atlas Search CJK analyzer = long-term but not viable single-VM.

R4-F2 [med] TTL cache: reorderCategories/reorderSections/reorderItems (config-items.service.ts:245-277) never call bustTreeCache → stale tree up to 60s after reorder. Every other mutator busts (lines 108,123,143,164,179,194,218,229,238). Fix: add this.bustTreeCache() to each reorder method.

R4-F3 [low] Version-decouple: final edits between autosaves 1-4 of a 5-window may not get a version entry if session ends. NOT data loss (note content saved every autosave; manual save always versions). data-history completeness gap. Fix direction: unmount flush if count%5!=0.

R4-F4 [no finding] snapshot hint versioning.service.ts:266-276: guard version<=targetVersion sound; hint only injected when doc IS the snapshot being reconstructed (hint.version===targetVersion always), never accepts hint>target. Fallback $lte correct.
