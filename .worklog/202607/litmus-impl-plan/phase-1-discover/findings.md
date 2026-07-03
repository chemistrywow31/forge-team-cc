# Findings — litmus-impl-plan / phase-1-discover

(Authored by spec-analyst in dispatch a6dc847a; persisted by conductor after the agent's Write to
this filename was blocked — see decisions.md note. Content verbatim.)

## F-1 — Nature. The `litmus-impl-plan` deliverable is a PLANNING PACKAGE (so a downstream team can build Litmus to completion), NOT Litmus code. Litmus source root = `litmus/` (user-decisions ruling 3); package lands in `.forge/changes/litmus-impl-plan/`. This phase only consolidates scope/scale/inventory.

## F-2 — Scale: LARGE (confirmed, not inflated). Build = 2.5–3.0 FTE × 10 wks across 8 capabilities (F1–F8), two nested state machines (§4.1/§4.2), a statistical regression subsystem (§5), CLI surface (§8.2), four Web pages + one label form (§8.1), 7 DoD items (§9.6). Milestone split required; MUST mirror spec §9.5 (W1–2…W9–10), not a re-invented one.

## F-3 — Deliverable inventory (owner brief → package file → owning phase → constraining spec):
- requirements substrate → `spec-delta.md` (all `## ADDED`) + `design.md` + `uat.md` + glossary seed → specify/spec-analyst → §1.2,§2,§3,§4,§5,§6,§7,§8,§9.6,§10
- 細部 task → 5 milestone XML task plans, verify-command per task → plan/task-planner → §9.5,§9.6,F1–F8
- 開發順序 → dependency graph across the 5 plans (domain+state machine+RACI+CLI skeleton first; label form is W5–6 golden-set foundation, non-deferrable; inbox+report skeletons parallel the gate W7–8) → plan → §9.5,§8.5,§8.3–8.4
- 進度管理 → milestone→DoD traceability matrix + HANDOFF.json/STATE.md conventions for the build → plan → §9.5,§9.6
- 啟動腳本 → dev-bootstrap skeleton + task spec (uv env, DB migrate, seed synthetic std, run API+worker) → plan spec→build final → §6.2,§7,stack-python
- docker build 腳本 → Dockerfile + docker-compose.yml skeleton + task spec (API, worker, Postgres 16, object-store/FS) → plan spec→build final → §6.2,§7,D-2
- 測試案例 → `test-cases.md` mapping to 7 DoD + F1–F8 + statistical/guard invariants, RED-first → plan seed→build/test-engineer → §9.6,§5.2,§4,§8.7
- 功能文件 → per-capability docs F1–F8 + CLI ref (§8.2) + UX API contract (§8.6) + a11y contract (§8.7) → specify+plan → §1.2,§8.2,§8.6,§8.7

## F-4 — Requirement source map (specify phase; greenfield → all ADDED). Structural invariants MUST be DB/API-level MUSTs with the spec's own oracles: `approved_by≠produced_by` DB constraint (§2.1); state-machine skip-prevention (§4); non_negotiable fail = no override branch (§3,§4.2); evidence-receipt approve guard → 422 on missing receipt (§4.2,§8.3); fingerprint mismatch → cross-fingerprint compare refused (§3,§8.4); append-only SHA-256 chain independently verifiable (§5.4,§8.2). Statistical gates as hard reqs: paired-diff mandatory, no overlapping-CI compare, per-slice verdict, K-resampling, judge temp 0–0.1 (§5.2). The 7 DoD items (§9.6) are ready-made UAT scenarios (riskiest first = DoD 2 hard-block). a11y (§8.7) is MUST per DoD 6–7, not best-effort.

## F-5 — Residual ambiguities (each defaulted; none blocks phase-1): (1) script depth → skeleton+task spec, final in build (D-3); (2) first-standard/golden-set ground truth = owner domain input, ship synthetic worked example (D-4); (3) §11 Q1 ROI numbers = owner business input, out of scope (F-6). Flag (1)+(2) to the owner at the spec gate.

## F-6 — Out of scope (§1.3,§11): LLM gateway (integrate LiteLLM if needed); tracing platform (Langfuse/LangSmith); multi-agent crew (Level 4, not built); multi-tenant SaaS + fine-grained SSO/RBAC (tenant key reserved only); any AI auto-approve path (nonexistent); ROI numbers; real first-standard content. Red-team stays on promptfoo (Adopt).

## F-7 — Greenfield. No Litmus spec under `.forge/specs/` → spec-delta is entirely `## ADDED`; merges into new living specs at ship. Project root `litmus/`.
