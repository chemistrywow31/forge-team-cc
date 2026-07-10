# notes-code-review-m2-iter2 — M2 修復範圍 mini re-review(第 2 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a5b5a29491bb8067d),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-5-build-m2.
> Review range: cddn 5dcdc71..6259a32 (2 commits) on meet_ver_v2. Persisted verbatim by conductor.

VERDICT: SHIP (range 5dcdc71..HEAD)

EVIDENCE (verified):
- F1 resolved: TC-R03-03 now asserts toast ABSENT at initial render (queryByText not.toBeInTheDocument), drives REAL delete via NoteCard aria-label="Delete note" (note-card.tsx:38) → ConfirmDialog role="dialog" (modal.tsx:53) → confirm, asserts restoreNote called ONCE with activeNote._id (not ''). TC-R03-01/02 assertions not weakened (queryBy→getBy tightened).
- F2 resolved: toast now `{lastDeletedId !== null && ...}` — conditional mount, panel-state-independent (dashboard-view.tsx:114); refetchTrash() on delete (:90) → undo reachable panel-open. TC-R03-04 covers it.
- F5 resolved: panel restore calls refetchTrash() after restoreNote (dashboard-view.tsx:170-172).
- F3 resolved: en.dashboard.restore + zh.dashboard.undoRestore removed; no source refs remain (version-timeline t('restore') is a different namespace key).
- F4 skip sound: test mock returns keys verbatim → CJK-literal keys retained both locales; normalizing would break getByText queries. Justified.
- Toast unmount honest: opacity+pointer-events classes deleted, replaced by conditional render. No ghost DOM.
- Scope: only 4 files; test edits confined to de5362e (test-engineer); fix confined to 6259a32. No swept files, no BE touch.

FINDINGS: none high/med. One nit (low, non-blocking): TC-R03-04 condition-B fallback uses closest('div') — brittle to markup nesting, but condition A (toast visible) holds under the fix; harmless.

Test-expectation edits pre-sanctioned: iter-1 conductor ruling authorized the test's owner to TIGHTEN assertions, no spec change (notes-code-review-m2-iter1.md CONDUCTOR RULING).

STATUS: DONE
