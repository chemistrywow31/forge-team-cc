# notes-code-review-m1-iter1 — M1 diff-vs-spec 審查(第 1 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a4e1c6803a77f5573),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-4-build-m1.
> Review range: cddn 0eaad496..2d0f7cb (9 commits) on meet_ver_v2. Persisted verbatim by
> conductor per dispatch-hygiene.md (code-reviewer path policy allows no writes).

VERDICT: NEEDS_WORK (2 med JUDGMENT items → spec-scope adjudication, not build defects; all enumerated scenarios pass, suite 434 GREEN)

EVIDENCE:
- [R-06] satisfied: TC-R06-01 asserts 0 fetches in-window + exactly 1 (final query) after 300ms; SearchBar debounce is the real gate (dashboard-search-debounce.test.tsx:64,76-78). done-noop justified.
- [R-09] satisfied: 30s timeout→abort→STREAM_TIMEOUT_ERROR+sending=false (use-chat.ts:96-101,176-187); timer cleared on completion/error/unmount (174,176,58-62); signal threaded to fetch (api-stream.ts:49); WW#11 preserved (TC-R09-02 GREEN).
- [R-12] enumerated scenarios satisfied: version-timeline 35/41/84 + recording-panel + Tiptap title= all i18n'd; keys in BOTH locales (verified). RED→GREEN honest.
- [R-17] satisfied: 4 gzip directives at nginx.conf:1-4; /_next/static/ cache block untouched.
- [R-18] partial: docker limits + maxPoolSize done (type-checks clean); body-font preload sub-item SKIPPED — Noto_Sans_TC still preload:false (layout.tsx:19).
- [R-21] satisfied: nav gated minRole:'master' (app-shell.tsx:169,210-217); TC-R21-01/02 pin absent/present by role. done-noop justified.
- ORACLE: full frontend suite 434 pass / 43 files / 0 fail. setup.ts global-mock change = no regression.
- SCOPE: diff = 17 files, all M1-traceable; ~27 untracked files NOT swept into any commit.

FINDINGS:
1. [JUDGMENT][med] R-18 body-font preload scenario not produced — layout.tsx:19 keeps preload:false. next/font CJK ruling technically sound BUT spec scenario ("head 出現對應 preload link") is checkable and currently fails. Fix: amend R-18 OR set preload:true (latin-slice links satisfy literal scenario).
2. [JUDGMENT][med] R-12 residual user-visible English outside plan's enumerated lines: version-timeline.tsx:71 `audio`, rich-text-editor.tsx `Text`/`Highlight` section-label spans. Plan T03 scope done correctly, but R-12 MUST = "all user-visible". Fix: amend R-12 scope OR follow-up wraps the 3 fragments (mechanical: 3 keys×2 locales).
3. [MECHANICAL][low] recording-panel.tsx:171 idle state renders t('stopped')/"已停止"; idle≠stopped semantically. Optional: add `idle` key.
4. [MECHANICAL][low] commit 556bb43 type `infra(...)` deviates from plan's `perf(frontend,infra)`. Cosmetic.

SCOPE-CHECK: none — every hunk maps to M1-T01..T06; no smuggled work; untracked files untouched.

NOTES: SSE abort belt-and-suspenders (abortPromise + fetch-signal) is not a leak (reader released via fetch-abort, api-stream.ts:121-123). Findings 1-2 touch NO test expectations. Preserve-lines honored: /_next/static/ cache intact, Serif preload:false, SSE append path unchanged.

CONDUCTOR RULING (2026-07-10): findings 1-3 resolved IN BUILD without spec amendment — F2+F3 are mechanical i18n completion satisfying R-12 as written; F1 attempts the literal scenario (subsets:['latin']+preload:true), falling back to amendment-with-evidence if the build rejects it. F4 noted, no action. Fix pair: M1-F1r (test-engineer RED) → M1-F1 (implementer). Fresh mini-review on the fix range before the M1 gate.

STATUS: DONE_WITH_CONCERNS
