# References — litmus-impl-plan / phase-1-discover

Sources consulted for scope, scale, and deliverable-inventory consolidation.

## Primary source (system spec)
- `/Users/wow/wrk/side_proj/t-team/litmus-system-spec.md` (Litmus v0.2, 2026-07-04, read-only, outside repo). Sections cited downstream:
  - §1.2 F1–F8 core capabilities (In Scope); §1.3 Out of Scope.
  - §2 RACI + three-power separation (`approved_by ≠ produced_by` as DB constraint); §2.3 minimum-staffing honesty (2-FTE floor, 1-person degraded markers).
  - §3 domain model (Standard/StandardVersion/GoldenSet/GoldenItem/JudgeConfig/JudgeCalibration/TargetConfig/Run/RunResult/Baseline/ChangeSet/Approval/EvidenceReceipt/AuditRecord) + fingerprint definition + non_negotiable flag.
  - §4.1 StandardVersion state machine; §4.2 ChangeSet state machine + evidence-receipt approve guard.
  - §5 regression/backtest heart: §5.1 trigger matrix, §5.2 statistical gates (paired diff, n≈246, bootstrap<100, per-slice, K-resampling), §5.3 backtest, §5.4 baseline ledger.
  - §6 C4 architecture (monolith + same-DB queue table `FOR UPDATE SKIP LOCKED`, single DB, single VM + Docker Compose).
  - §7 tech stack (Python 3.12 + FastAPI + Pydantic; PostgreSQL 16; thin Runner <300 lines + Provider Adapter; scipy + custom paired/bootstrap; SSR Jinja/htmx; append-only SHA-256 audit chain).
  - §8 interface spec: §8.1 CLI-first + four-page Web + one label form; §8.2 CLI command surface; §8.3 approval inbox + receipt guard; §8.4 read-only report pages; §8.5 SME label form; §8.6 UX API contract; §8.7 accessibility NFR (WCAG 2.2 AA + WAI-ARIA APG).
  - §9 team + milestones: §9.5 W1–2…W9–10 milestone table; §9.6 seven-item Definition of Done.
  - §10 risk / AI failure modes + built-in mitigations.
  - §11 decision-tree trace (Q1 ROI needs owner traffic+incident cost at release; Q3 Level 2–3, no multi-agent; Q4 first standard = owner's highest-frequency use case).
  - §12 open decisions D-1/D-2/D-4 (defaults) and D-3 (already ruled: SSR+htmx).
  - §13 traceability (upstream evidence chains).

## Owner rulings (user statement)
- `.worklog/202607/litmus-impl-plan/phase-1-discover/user-decisions.md` — owner brief (task = turn the spec into a complete implementation-planning package: detailed tasks, progress mgmt, dev order, startup scripts, docker build scripts, test cases, feature docs) + rulings: DB=PostgreSQL 16 (spec §7 upheld over owner's initial MongoDB lean); project location = `litmus/` subdir of this repo; D-1/D-2/D-4 accept §12 defaults; backend Python; frontend per D-3 SSR+htmx.

## Skills (protocol references)
- `.claude/skills/forge-discover/SKILL.md` — interview cadence + scale classification + proposal template.
- `.claude/skills/forge-write-spec/SKILL.md` — spec-delta (ADDED/MODIFIED/REMOVED) + design + ADR-lite templates; read living specs first.
- `.claude/skills/stack-python/SKILL.md` — uv/ruff/mypy/pytest greenfield defaults (informs script + test-case deliverables).

## Living specs / prior artifacts
- `.forge/specs/` — no established Litmus capability spec found; this is a greenfield system. Whole requirement set will be authored as `## ADDED`.
- `.forge/changes/litmus-impl-plan/` — not yet created; deliverables land here in the specify + plan phases.

## Not directly accessed (declared)
- Upstream evidence chains named in spec §13 (`ai-output-governance-report.html`, `.worklog/.../ai-output-governance-audit/`, u-team `litmus-uiux-adversarial/`, `ai-eval-benchmark-guide.md`) were NOT opened this phase. No established reference consulted beyond the spec's own summaries of them; they are the spec's provenance, not required to consolidate the planning-package scope.
