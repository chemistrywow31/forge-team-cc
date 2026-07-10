# notes-code-review-m3-iter2 — M3 修復範圍 mini re-review(第 2 輪)

> Attribution: authored by code-reviewer (subagent, model opus, agentId a9f54ec7491155861),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-6-build-m3.
> Review range: cddn 4f01ed4..7976285 (2 commits). Persisted verbatim by conductor.

VERDICT: SHIP (scoped to 4f01ed4..7976285)

EVIDENCE (read + traced):
- F1 resolved: profile-settings.tsx:384/385/422/423/461/462 token-routed; --danger/--success pre-exist globals.css:21-23,67-69,113-115 (all 3 themes); test asserts className. No text-red-600/text-green-600 at cited sites.
- F2 resolved: login-form.tsx:22 rejects `\` + `%5C` after path/scheme guards, before return true; RED test %2F%5Cevil.com → /dashboard.
- F3 resolved: side-panel.tsx:342 `{audioEnabled &&}`; flag-on keep-mount (hidden when inactive) intact :344-345; disabled-tab chrome :304 intact; TC-R11-FLAG-OFF-01 asserts absence when flag-off.
- Tests: split correct (3022e13 RED / 7976285 fix); no pinned assertion weakened; edits confined to test commit.

FINDINGS: none blocking.
SCOPE-CHECK: none — 6 files, all trace to M3-T09/T09r (= review-fix pair M3-F1r/F1).

NOTE: the dispatch constraint's "role=alert intact" overstated the baseline — no role=alert exists at these specific error paragraphs (grep exit 1) and iter-1 never claimed one; fix is token-only per the actual finding. No a11y regression. The 2 out-of-range fe fails (owner untracked WIP use-target-user.test.ts) confirmed untouched.

STATUS: DONE
