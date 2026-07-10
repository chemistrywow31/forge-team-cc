# notes-code-review-m1-iter2 — M1 修復範圍 mini re-review(第 2 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a1a3c99447362508e),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-4-build-m1.
> Review range: cddn 2d0f7cb..f70eb3c (3 commits) on meet_ver_v2. Persisted verbatim by conductor.

VERDICT: SHIP (scoped to 2d0f7cb..f70eb3c; resolves iter-1 F1/F2/F3; suite 438 GREEN per conductor oracle)

EVIDENCE:
- [F1 resolved] layout.tsx:18-20 Noto_Sans_TC now subsets:['latin']+preload:true; Serif untouched at preload:false (layout.tsx:27). R-18 head-preload-link scenario now satisfiable.
- [F2 resolved] audio→t('audioLabel') (version-timeline.tsx:72); Text→t('textSectionLabel'), Highlight→t('highlightSectionLabel') (rich-text-editor.tsx:113,133). All 3 keys in BOTH en.json (196-197,262) + zh-Hant.json (196-197,262). R-12 "all user-visible EN" closed for these fragments.
- [F3 resolved] idle branch split from stopped (recording-panel.tsx:174-176): idle→t('idle')="Standby"/"待機", distinct from stopped="Stopped"/"已停止". Own key both locales.
- [mock honest] ab3f864 adds only `idle:'待機'` to local mock (recording-panel.test.tsx:51); no assertion weakened, no threshold relaxed.
- [no test-expectation edit by implementer] GREEN f70eb3c = 6 files, all source/JSON, zero *.test.tsx. Test files touched only in RED ed55ed6 (test-engineer) + mock ab3f864.
- [F4] cosmetic commit-type nit — not re-raised; no action, as ruled.

FINDINGS: none (high/med). Note (low, not blocking): TC-R12-06/07 assert absence via queryByText exact — they'd also pass if the toolbar failed to render; but the RED commit proved them failing against live code first, so the RED→GREEN transition is the honest gate. Acceptable.

SCOPE-CHECK: none — 3 commits, all range-traceable to review-fix tasks M1-F1r/F1 (commit-labeled M1-T08r/T08 per commit-msg hook format). ~27 untracked files remain untracked, identical to iter-1, NOT swept.

TDD ordering honest: RED (test-engineer) → mock repair (test-engineer) → GREEN (implementer).

STATUS: DONE
