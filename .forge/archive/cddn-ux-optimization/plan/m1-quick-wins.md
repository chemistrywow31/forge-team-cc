# M1: cddn-ux-optimization — Quick wins (external-oracle-dense, low risk)
Reqs: R-06 R-09 R-12 R-17 R-18 R-21 | Wave: 1 | Overnight-safe: YES (build/verify-dominated)
Commit repo: `/Users/wow/wrk/side_proj/cddn` (its own git). Commit format `{type}({scope}): {summary} (M1-T##)`.
Gate rhythm: 1 human gate at end of M1 (batch UAT).

> Segmented into Plan-blocks A/B/C, each ≤3 tasks and independently ≤50% implementer budget. Execute blocks in order; within a block, tasks are strictly sequential (wave=1). Infra tasks (T01/T02) carry no RED — their external oracle is curl/build, which decides fully (EC-3). All other tasks are RED-paired: test-engineer writes T##r (fails for the right reason) before implementer runs T##.

---

## Plan-block A — infrastructure quick wins (no RED; curl/build oracle)

<task id="M1-T01" files="/Users/wow/wrk/side_proj/cddn/nginx/nginx.conf" skippable="false">
  <objective>nginx returns Content-Encoding: gzip for text/JS/CSS/JSON responses without disturbing the immutable static cache.</objective>
  <context>R-17; design.md §群D + verify-oracle row "基礎設施"; assessment T10. preserve: WORKS-WELL #7 nginx `/_next/static/` 365d immutable cache block — gzip directives are additive, do NOT edit the cache location.</context>
  <steps>1. In the http (or server) block, add `gzip on; gzip_types text/html application/javascript application/json text/css application/xml; gzip_min_length 256; gzip_vary on;`. 2. Do not modify the existing `/_next/static/` location or its cache headers. 3. Validate config syntax with the nginx image's `nginx -t` (docker-compose.prod.yml nginx service) OR document the exact one-liner in the commit body if the container isn't runnable in-session.</steps>
  <verify>docker compose -f /Users/wow/wrk/side_proj/cddn/docker-compose.prod.yml config && cd /Users/wow/wrk/side_proj/cddn && curl -sI -H 'Accept-Encoding: gzip' http://localhost/_next/static/... | grep -i 'content-encoding: gzip'   # [oracle: the curl Content-Encoding check is the pass/fail; run against a prod-profile container. If no container is up in-session, verify = `nginx -t` on the edited conf inside the nginx image + grep the conf for the four gzip directives; the live curl is confirmed at batch UAT.]</verify>
  <done>Config contains all four gzip directives; `/_next/static/` cache block unchanged; commit `perf(nginx): enable gzip for text responses (M1-T01)`.</done>
</task>

<task id="M1-T02" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/app/layout.tsx, /Users/wow/wrk/side_proj/cddn/docker-compose.prod.yml, /Users/wow/wrk/side_proj/cddn/packages/backend/src/app.module.ts" skippable="false">
  <objective>Body font (Noto_Sans_TC) is preloaded, prod docker declares memory limits, and Mongoose sets maxPoolSize — none regressing existing build.</objective>
  <context>R-18; design.md §群D + verify-oracle "基礎設施"; assessment T10 MED-2/MED-3. Serif (title) font stays preload:false. docker-limits + maxPoolSize sub-items are P3 (skippable if they destabilize compose — log and continue).</context>
  <steps>1. In layout.tsx set `preload: true` on the `Noto_Sans_TC` (body) next/font declaration; leave the Serif (title) font `preload: false`. 2. In docker-compose.prod.yml add `deploy.resources.limits.memory` to frontend + backend services. 3. In app.module.ts MongooseModule.forRoot options add `maxPoolSize` (a sensible default e.g. 10). 4. Run the frontend build and confirm no new warnings/errors.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run build -w packages/frontend && npm run type-check -w packages/backend && docker compose -f docker-compose.prod.yml config   # build success + the head preload link is confirmed by inspecting the built HTML/head for the Noto_Sans_TC preload <link>; docker config validates the limits YAML. [oracle: FOUT reduction itself is UAT-visual.]</verify>
  <done>Build passes; built head contains a Noto_Sans_TC preload link; compose config valid with memory limits; backend type-checks with maxPoolSize; commit `perf(frontend,infra): preload body font, add docker limits + mongoose maxPoolSize (M1-T02)`.</done>
</task>

---

## Plan-block B — i18n + debounce (RED-paired, vitest oracle)

<task id="M1-T03r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/version-history/__tests__/version-timeline.test.tsx (NEW), /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/asr/__tests__/recording-panel.test.tsx (NEW)" skippable="false">
  <objective>RED: assert the version-timeline and ASR recording-panel render zh-Hant copy (not "Version History"/"No versions yet"/"Restore this version"/"idle") under the zh-Hant provider.</objective>
  <context>R-12; test-cases TC for R-12; assessment T12 evidence `version-timeline.tsx:35,41,84`, `recording-panel.tsx:167-169`. RED must fail against current hardcoded English.</context>
  <steps>1. Render VersionTimeline wrapped in NextIntlClientProvider(locale=zh-Hant) with the repo's messages; assert the heading/empty/restore texts equal the zh-Hant message values, not the English literals. 2. Same for RecordingPanel recordingState display. 3. Run and confirm each new test FAILS on the current English literals (paste failure tail in the commit).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run version-timeline.test recording-panel.test   # expected: RED (assertions fail on English literals)</verify>
  <done>Both tests exist and fail for the right reason; test-cases.md rows RED; commit `test(i18n): RED zh-Hant assertions for version-timeline + recording-panel (M1-T03r)`.</done>
</task>

<task id="M1-T03" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/version-history/components/version-timeline.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/asr/components/recording-panel.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/notes/components/rich-text-editor.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/messages/zh-Hant.json" skippable="false">
  <objective>Route the hardcoded English fragments (version timeline, ASR recordingState, Tiptap toolbar titles) through next-intl so zh-Hant renders Chinese.</objective>
  <context>R-12; design.md §群B/§群E i18n; makes M1-T03r GREEN. preserve: add no new display logic; reuse existing keys where present, add missing keys to zh-Hant.json (and en.json) only.</context>
  <steps>1. Replace `version-timeline.tsx:35/41/84` literals with `t('...')` using the version-history namespace (add keys if absent). 2. Replace `recording-panel.tsx` recordingState literals with i18n. 3. Replace Tiptap toolbar `title=` literals in rich-text-editor.tsx with i18n. 4. Add any missing keys to both en.json and zh-Hant.json. 5. Re-run the M1-T03r tests to GREEN. 6. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run version-timeline.test recording-panel.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M1-T03r tests GREEN; no hardcoded EN in the three files; commit `feat(i18n): route version-timeline/ASR/Tiptap strings through next-intl (M1-T03)`.</done>
</task>

<task id="M1-T04r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/__tests__/dashboard-search-debounce.test.tsx (NEW)" skippable="false">
  <objective>RED: assert typing 5 characters into the dashboard search fires exactly one fetch ~300ms after the last keystroke, not one per character.</objective>
  <context>R-06; assessment T4 evidence `dashboard-view.tsx:55-58`. Use fake timers. RED fails against current per-keystroke fetch.</context>
  <steps>1. Mock the notes-list fetch; render the dashboard search input with vi.useFakeTimers. 2. Type 5 chars; advance timers 300ms; assert fetch called once with the final query. 3. Confirm test FAILS now (fetch called 5×).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run dashboard-search-debounce.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason; test-cases.md row RED; commit `test(dashboard): RED search-debounce single-fetch assertion (M1-T04r)`.</done>
</task>

---

## Plan-block C — debounce impl + SSE abort + numerology nav (RED-paired)

<task id="M1-T04" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/components/dashboard-view.tsx, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/dashboard/hooks/use-notes.ts" skippable="false">
  <objective>Add 300ms debounce to the dashboard search so fetch fires once after typing settles.</objective>
  <context>R-06; design.md §群D debounce; makes M1-T04r GREEN. preserve: existing search result behavior + ApiError handling.</context>
  <steps>1. Introduce a 300ms debounce on the search term before it triggers the fetch (a small useDebouncedValue hook or inline setTimeout/clear). 2. Keep the final query identical to today's. 3. Re-run M1-T04r to GREEN. 4. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run dashboard-search-debounce.test && npm run type-check -w packages/frontend</verify>
  <done>M1-T04r GREEN; commit `perf(dashboard): 300ms debounce on search input (M1-T04)`.</done>
</task>

<task id="M1-T05r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/prompts/__tests__/use-chat-abort.test.ts (NEW)" skippable="false">
  <objective>RED: assert a stalled SSE stream aborts at the timeout (~30s, fake-timed) → chat enters error state with a retryable message and sending is cleared; and that normal chunk flow still renders progressively.</objective>
  <context>R-09; assessment T11 evidence `api-stream.ts:44`, `use-chat.ts:80`. preserve: WORKS-WELL #11 progressive render. RED fails now (no AbortController/timeout).</context>
  <steps>1. Mock apiStream to hang; render/drive use-chat with fake timers; advance 30s; assert error state + sending=false. 2. Add a second case: chunks arrive → placeholder→append→done still works. 3. Confirm the timeout case FAILS now (UI stays sending forever).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-chat-abort.test   # expected: RED on the timeout case</verify>
  <done>Test exists, fails for the right reason; test-cases.md rows RED; commit `test(prompts): RED SSE timeout→error + progressive-render preservation (M1-T05r)`.</done>
</task>

<task id="M1-T05" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/lib/api-stream.ts, /Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/prompts/hooks/use-chat.ts" skippable="false">
  <objective>Thread an AbortSignal through apiStream and add a 30s timeout in use-chat that aborts → error state with a retryable message, without breaking progressive rendering.</objective>
  <context>R-09; design.md §群E SSE abort. Model sonnet (control-flow across lib+hook; override of the S/haiku size hint — AbortSignal + timeout + error-state wiring is judgment-bearing and WW#11-critical). preserve: WORKS-WELL #11 SSE placeholder→append→done. makes M1-T05r GREEN.</context>
  <steps>1. Add an optional `signal: AbortSignal` param to apiStream's fetch and pass it to `fetch(..., { signal })`. 2. In use-chat create an AbortController + 30s timeout; on timeout call abort and set error state ("回應逾時,請重試", i18n) and clear sending. 3. Clear the timer on normal completion/unmount. 4. Keep the progressive-render append path untouched. 5. Re-run M1-T05r to GREEN. 6. type-check + lint.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run use-chat-abort.test && npm run type-check -w packages/frontend && npm run lint -w packages/frontend</verify>
  <done>M1-T05r GREEN (both cases); commit `feat(prompts): SSE AbortSignal + 30s timeout→retryable error (M1-T05)`.</done>
</task>

<task id="M1-T06r" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/features/auth/lib/auth-guard.tsx (test target via nav) — test file: /Users/wow/wrk/side_proj/cddn/packages/frontend/src/components/layout/__tests__/numerology-nav-visibility.test.tsx (NEW)" skippable="true">
  <objective>RED: assert the global numerology-test nav entry is hidden for a non-master user and visible for a master user.</objective>
  <context>R-21 [OQ-4 resolved: master-only, nav-fix only]; assessment KU-6 evidence app-shell nav entry `minRole=master`. RED fails if the entry currently shows regardless of role. skippable=true (P3 nav consistency).</context>
  <steps>1. Locate the component that renders the global numerology-test nav link (app-shell / bottom-nav). 2. Render it with a non-master user context → assert the numerology entry is absent; with a master user → present. 3. Confirm the non-master case FAILS now (entry shown to non-masters).</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run numerology-nav-visibility.test   # expected: RED</verify>
  <done>Test exists, fails for the right reason (or documents that current behavior already gates — then this + M1-T06 are marked done-noop and skipped); commit `test(nav): RED numerology entry hidden for non-master (M1-T06r)`.</done>
</task>

<task id="M1-T06" files="/Users/wow/wrk/side_proj/cddn/packages/frontend/src/components/layout/app-shell.tsx" skippable="true">
  <objective>Hide the global numerology-test nav entry for non-master users so the master-only route has no dangling entry point.</objective>
  <context>R-21; design.md park-note "numerology 僅修導航". Exact file confirmed at plan time by the mapper as app-shell.tsx:169 (implementer: verify the nav-entry lives here; if it is bottom-nav-bar.tsx, edit that instead — one nav file, ≤1 file touched). preserve: master users still see it; do not change route behavior. makes M1-T06r GREEN.</context>
  <steps>1. Gate the numerology-test nav entry render on the user's role === master (reuse the existing minRole/role check used by other master-only entries). 2. Do not touch the numerology page itself or its access guard. 3. Re-run M1-T06r to GREEN. 4. type-check.</steps>
  <verify>cd /Users/wow/wrk/side_proj/cddn && npm run test -w packages/frontend -- --run numerology-nav-visibility.test && npm run type-check -w packages/frontend</verify>
  <done>M1-T06r GREEN; commit `fix(nav): gate numerology-test entry to master role (M1-T06)`.</done>
</task>

---
## Task order + dependency reason (one line each)
- M1-T01 first: standalone infra, zero code coupling.
- M1-T02 after T01: standalone config; independent, ordered for a clean infra batch.
- M1-T03r → M1-T03: RED before GREEN (i18n); T03 depends on its failing test.
- M1-T04r → M1-T04: RED before GREEN (debounce); independent of i18n.
- M1-T05r → M1-T05: RED before GREEN (SSE abort); independent.
- M1-T06r → M1-T06: RED before GREEN (nav); skippable last so a non-issue can't block the batch.
