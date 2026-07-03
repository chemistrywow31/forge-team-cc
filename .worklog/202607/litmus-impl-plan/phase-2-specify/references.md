# References — litmus-impl-plan / phase-2-specify

## Consumed inputs
- `/Users/wow/wrk/side_proj/t-team/litmus-system-spec.md` v0.2 — requirement-bearing sections re-scanned: §1.2 (F1–F8), §1.3 (out of scope), §2.1/§2.3 (RACI, duty separation, 1-person degraded markers), §3 (domain model, fingerprint, non_negotiable flag), §4.1/§4.2 (state machines + receipt guard), §5.1–5.4 (trigger matrix, statistical gates, backtest, baseline ledger), §6.2 (C4 container), §7 (tech stack), §8.1–8.7 (interfaces, CLI, inbox, reports, label form, UX API contract, a11y), §9.5 (milestones), §9.6 (7 DoD), §10 (risks), §12 (D-1/D-2/D-4 + D-3 ruled).
- `.worklog/202607/litmus-impl-plan/phase-1-discover/findings.md` — F-3 deliverable inventory, F-4 requirement source map, F-5 residuals, F-6 out-of-scope, F-7 greenfield.
- `.worklog/202607/litmus-impl-plan/phase-1-discover/decisions.md` — D-20260704-1..5 (planning-package framing, large lane, script-skeleton default, owner-input default, ADDED-only).
- `.worklog/202607/litmus-impl-plan/phase-1-discover/user-decisions.md` — owner rulings (BC1–BC7 sources).
- `.claude/skills/forge-write-spec/SKILL.md` — spec-delta / design / ADR-lite / self-check templates.
- `.claude/skills/stack-python/SKILL.md` — uv/ruff/mypy/pytest defaults (source tree + scripts + test verify commands).

## Living-spec consistency check
- `.forge/specs/` — enumerated: only `.gitkeep`. No Litmus capability spec exists → confirms greenfield → spec-delta is entirely `## ADDED` (no MODIFIED/REMOVED). No contradiction possible with an absent living spec.
- `.forge/changes/litmus-impl-plan/` — was empty before this phase; now holds spec-delta.md, design.md, uat.md (authored this phase).

## Not accessed
- Upstream evidence chains in spec §13 (report HTML, u-team adversarial worklog, benchmark guide) — not opened; the source spec's summaries suffice for requirement extraction. No established external reference consulted beyond the spec.
