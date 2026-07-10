# notes-code-review-m4-iter2 — M4 修復範圍 mini re-review(第 2 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a44198404f22203e5),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-7-build-m4.
> Review range: cddn 99a74b2..cde03b8 (2 commits). Persisted verbatim by conductor.

VERDICT: SHIP (range 99a74b2..cde03b8)

EVIDENCE:
- (a) TAB-09 green + flat: tab is single button[role=tab], no nested interactive (apg-tabs.test.tsx:361-366; side-panel.tsx:345-369). Roving tabindex (354), aria-selected/controls/disabled + title on the button itself (350-353).
- (b) Guard migration = token-only: sampled hunks change getByRole('button'→'tab'), same accessible names, surrounding asserts intact (versions-tab:179, recording-persist:285-329, auth-redirect:379/395). Handler type HTMLDivElement→HTMLButtonElement matches new element.
- (c) Behavior unchanged: arrow nav over enabledTabs (322-332); disabled-skip guards on onClick/onKeyDown; keep-mount ASR aria-hidden + no tabpanel role when inactive (377-389); disabled tab never becomes activeTab so its tabIndex stays -1; aria-disabled (not native disabled) per R-20 guard intent.
- (d) Commit split clean: f236ec4 test-only, cde03b8 source-only — implementer touched 0 tests.
- (e) No swept files: 5 files, all traceable.

FINDINGS: none high/med. Iter-1 FINDING-2 (nested-interactive double-name) RESOLVED. Iter-1 FINDING-1 (modal fallback) stands as KEEP/low.
Oracle 494/496 (2 = known owner WIP) consistent.

STATUS: DONE
