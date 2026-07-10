# notes-code-review-m4-iter1 — M4 diff-vs-spec 審查(第 1 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId ab1a3f2bf6c56b999),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-7-build-m4.
> Review range: cddn 7976285..99a74b2 (6 commits). Persisted verbatim by conductor.

VERDICT: SHIP (with FINDING-2 med logged as UAT listen-for / fast-follow)

EVIDENCE:
- [R-13] satisfied: useId stable id + aria-invalid/aria-describedby→errorId, role=alert kept (input.tsx:24-32,46-47,61). TC-R13-01..04 GREEN (14/14).
- [R-14] satisfied: focus-in on open, Tab/Shift-Tab trap recompute on keydown, Esc+scroll-lock+restore-if-in-DOM (modal.tsx:51-109,113-120,82). TC-R14-01..03 GREEN.
- [R-15] satisfied: role=tablist/tab/tabpanel, aria-selected/controls/labelledby, roving tabindex on the tab, ArrowL/R skip disabled, disabled tabs present+aria-disabled (side-panel.tsx:314-393); role=log/aria-live=polite (transcript-display.tsx:51); role=status (chat-panel.tsx:140). 40/40 M4 GREEN.
- M2/M3 guards GREEN 6/6; keep-mount ASR aria-hidden when inactive, tabpanel role only when active.
- No test edits by implementers; no swept files; 2 FE fails = owner WIP (out of range, untouched).

ADJUDICATIONS:
(1) modal restore fallback — KEEP: DOM-guarded (document.contains), bounded degradation, better than no-restore for the common case. [low]
(2) nested div[role=tab]>button — acceptable-to-ship but real AT anti-pattern (inner named button not aria-hidden → double-name exposure); correct fix = flatten to button role=tab + migrate 7 pre-existing getByRole('button') tab guards to getByRole('tab') (test-engineer, sanctioned). Reviewer routed to UAT listen-for; see conductor ruling below. [med]

SCOPE-CHECK: none — 5 source hunks map to R-13/14/15; login-form untouched is correct (Input owns error rendering; plan step was conditional).

CONDUCTOR RULING (2026-07-10): FINDING-2 fixed NOW (not deferred to UAT) — the answer is already known (APG discourages nested interactive in tab; double-exposure predictable), the fix direction is reviewer-specified, and deferring costs an extra UAT round-trip on a foregone conclusion. Guard-query migration (button→tab, same accessible names) preserves the guards' intent exactly (spec scenarios unchanged) and is sanctioned as semantic tightening per the established trail (D-M2-1 precedent). Fix pair M4-F1r/F1 follows; mini re-review before GATE M4.

STATUS: DONE_WITH_CONCERNS
