# References — phase-3-plan (P3.0 roadmap + progress-management)

Sources consulted for the cross-milestone roadmap and progress-management framework.

- `.forge/changes/litmus-impl-plan/spec-delta.md` — R1–R26 (grouped A–F) + BC1–BC8 + open questions
  Q1 (script depth: skeleton in package) / Q2 (synthetic worked-example standard) / Q3 (ROI, out of
  scope). Source for the requirement-coverage allocation (roadmap §4) and R↔milestone homes.
- `.forge/changes/litmus-impl-plan/design.md` — Approach (monolith + worker + Postgres), "Proposed
  source tree `litmus/`" (exact file paths for tasks), DDL sketch, API surface (§8.6 shapes), CLI
  command map (§8.2), "Downstream deliverable inventory" item 1 (5 milestone plans mirroring §9.5) +
  item 2 (progress tracker: milestone→DoD→R traceability + HANDOFF/STATE conventions), ADR-lite
  D-20260704-10 (scripts skeleton→final).
- `.forge/changes/litmus-impl-plan/uat.md` — U1–U26; backbone U1–U7 = DoD 1–7 (riskiest-first),
  each citing its R. Source for the DoD↔UAT column in roadmap §5 and progress-management §3. Notes:
  U21–U26/U18–U20 need the synthetic worked-example standard (Q2); U1–U5 on real content await owner.
- `/Users/wow/wrk/side_proj/t-team/litmus-system-spec.md` — §9.5 里程碑 (W1–2 domain+SM+RACI+CLI skel;
  W3–4 Runner+Adapter(2)+fingerprint+Baseline; W5–6 golden governance+judge calibration+label form,
  地基工序 不得後置; W7–8 regression gate+paired stats+backtest+inbox+Run-report skeleton 隨閘門並行;
  W9–10 standard overview+replay+audit tab+chain export+驗收演練/AT 走查) and §9.6 DoD 1–7. Also §10
  (receipt-ritualization → acceptance-drill escalation), §11 Q1/Q4 (first standard = highest-freq use
  case, owner input), §12 D-1/D-2/D-4.
- `.claude/skills/forge-plan-tasks/SKILL.md` — task XML template (verbatim), hard rules (2–3 tasks/plan,
  ≤5 files/task, RED T{n}r precedes T{n}, one feature-or-refactor, verify mandatory), pseudo-XML note.
  Source for progress-management §1 schema and §5 budget rules.
- `.claude/skills/forge-test-cases/SKILL.md` — every R gets ≥1 case before impl (medium/large);
  coverage = requirements covered n/m + GAPS. Source for the R↔TC requirement in progress-management §3.
- CLAUDE.md (project constitution) — conductor workflow, State (HANDOFF.json/STATE.md update-before-gate),
  Rule 6 atomic commit format, wave=1, EC-2/EC-3/EC-5 (via `.claude/rules/execution-contract.md`).
  Source for progress-management §4 (HANDOFF contract) and §5 (build rules).

No established external reference found for the `verified.list` cumulative-Stop-hook convention — it is
an owner-approved local convention recorded in this change (see decisions.md D-P3-4).
