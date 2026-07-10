# Roadmap: cddn-ux-optimization — milestone execution plan

Large lane. 4 milestones, each runs the medium pipeline (test-engineer RED → implementer GREEN → hooks oracle → code-reviewer opus → human gate). Wave=1 throughout (strictly sequential build). Spec gate APPROVED 2026-07-10; all 5 OQ adopted at recommended defaults (HANDOFF.oq_resolutions).

**Target repo for ALL code commits: `/Users/wow/wrk/side_proj/cddn`** (external monorepo, own git). cddn HEAD at plan time: `0eaad496`. Forge state/worklog stay in forge-team-cc. Commit format: `{type}({scope}): {summary} ({M#-T##})`.

**Plan-budget note:** each milestone plan file is sized ≤50% of an implementer's usable context (assume 32K usable). Plans hold 2–3 tasks each; where a milestone carries more tasks than fit in one plan file the tasks are numbered continuously (T01, T02…) across sub-plan files but all belong to that milestone. M2 and M3 are large enough to warrant multiple plan files — but per forge-plan-tasks "2-3 tasks per plan file, overflow → next plan file", each milestone .md below is itself internally segmented into `Plan A/B/C` blocks, each block ≤3 tasks, each block a self-contained ≤50%-budget unit an implementer executes without loading its siblings.

---

## Milestone sequence + gate points

| # | Milestone | Reqs (in scope) | Plan file | Gate rhythm | Overnight-safe? |
|---|-----------|-----------------|-----------|-------------|-----------------|
| M1 | Quick wins (external-oracle-dense, low risk) | R-06, R-09, R-12, R-17, R-18, R-21 | `m1-quick-wins.md` | 1 human gate (batch UAT) | YES (build/verify-dominated) |
| M2 | Data safety + core UX (high risk, per-req gate) | R-04, R-01, R-02, R-03 | `m2-data-safety-core-ux.md` | per-requirement human gate | NO (data-safety judgment; R-04 opus) |
| M3 | Performance engineering | R-05, R-07, R-08, R-10, R-11, R-19, R-20 | `m3-perf.md` | human gate incl. perf UAT measurement | partial (perf SLA at UAT) |
| M4 | a11y contract `[OQ-1: WCAG 2.2 AA non-canvas]` | R-13, R-14, R-15 | `m4-a11y.md` | human gate incl. AT/axe UAT | partial (AT experience at UAT) |

Ordering rationale (design.md D-20260709-3): data safety (only irreversible loss, R-04) must precede performance; quick wins (high-return/low-risk) go first to build momentum and are the only overnight-eligible batch; a11y last so its gate never blocks the first three. R-16 (Konva keyboard) → v2, out of scope (OQ-1). T9 annotation/DivinationTerm → v2, out of scope (OQ-5).

**Hard gate preconditions already satisfied:** M2 needed OQ-3 (Versions tab restore) → RESOLVED restore. M4 needed OQ-1 (WCAG target) → RESOLVED AA non-canvas. M3 R-10 needed OQ-2 → RESOLVED stays M3. So no milestone is blocked on an open question; all four are executable in sequence.

---

## Requirement → milestone → task map

| Req | Title | Milestone | Task id(s) | RED task | Complexity | Model (final) |
|-----|-------|-----------|-----------|----------|-----------|---------------|
| R-17 | nginx gzip | M1 | M1-T01 | none (infra, curl oracle) | S | haiku |
| R-18 | body font preload + docker limits + maxPoolSize | M1 | M1-T02 | none (config, build/head oracle) | S | haiku |
| R-12 | i18n hardcoded EN fragments | M1 | M1-T03r, M1-T03 | M1-T03r | S | haiku |
| R-06 | dashboard search debounce | M1 | M1-T04r, M1-T04 | M1-T04r | S | haiku |
| R-09 | SSE AbortController + timeout | M1 | M1-T05r, M1-T05 | M1-T05r | S | sonnet |
| R-21 | numerology nav consistency | M1 | M1-T06r, M1-T06 | M1-T06r | S | haiku |
| R-04 | autosave optimistic lock (409) | M2 | M2-T01r, M2-T01 (BE), M2-T02r, M2-T02 (FE) | M2-T01r, M2-T02r | M | opus |
| R-01 | restore Versions tab | M2 | M2-T03r, M2-T03 | M2-T03r | S | sonnet |
| R-02 | version-restore confirm dialog | M2 | M2-T04r, M2-T04 | M2-T04r | S | sonnet |
| R-03 | trash bin UI + undo toast | M2 | M2-T05r, M2-T05 | M2-T05r | M | sonnet |
| R-05 | search text index + $text | M3 | M3-T01r, M3-T01 | M3-T01r | M | sonnet |
| R-07 | workbench first-load parallelization | M3 | M3-T02r, M3-T02 | M3-T02r | M | sonnet |
| R-08 | configTree preload/cache + autosave/version decouple | M3 | M3-T03r, M3-T03 (FE decouple), M3-T04r, M3-T04 (BE cache) | M3-T03r, M3-T04r | M | sonnet |
| R-19 | note-type/settings semantic color tokens | M3 | M3-T05r, M3-T05 | M3-T05r (char. R-19 profile-settings danger zone) | M | sonnet |
| R-20 | login redirect-to-target + flag tab disabled | M3 | M3-T06r, M3-T06 | M3-T06r | S | sonnet |
| R-10 | ASR store per-instance | M3 | M3-T07r, M3-T07 | M3-T07r | M | sonnet |
| R-11 | ASR tab-switch keeps recording + mobile save status | M3 | M3-T08r, M3-T08 | M3-T08r (char. workbench-layout danger zone) | M | sonnet |
| R-13 | form a11y (useId + aria-describedby/aria-invalid) | M4 | M4-T01r, M4-T01 | M4-T01r | S | sonnet |
| R-14 | modal focus management (trap + restore) | M4 | M4-T02r, M4-T02 | M4-T02r | M | sonnet |
| R-15 | APG tabs semantics + live-region | M4 | M4-T03r, M4-T03 | M4-T03r | M | sonnet |

Every behavior-changing task is RED-paired (test-engineer authors Tnr before implementer runs Tn). Infra/config-only tasks (M1-T01 gzip, M1-T02 font/docker) have no RED test — their external oracle is `curl -I` / `npm run build` + head-link inspection, which is sufficient per EC-3 (they change no application logic a unit test would assert).

---

## Danger-zone characterization-RED coverage (design.md risk table — binding)

Any task touching a large untested file gets a characterization-RED task FIRST (locks current observable behavior so the change is provably non-regressing):

| Danger-zone file | Lines | Touched by | Characterization-RED task |
|------------------|-------|-----------|---------------------------|
| `features/settings/components/profile-settings.tsx` | 603 | R-19 (settings error colors) | M3-T05r (test-engineer: characterize current settings render + error display before token swap) |
| `features/workbench/components/workbench-layout.tsx` | 428 | R-11 (tab-switch recording / lift state) | M3-T08r (characterize current tab-switch + panel mount behavior) |
| `packages/backend/src/versioning/versioning.service.ts` | 318 | R-08 (shared snapshot query — if BE decouple touches versioning) | M3-T04r (characterize current version-sequence behavior before decouple; keeps §8 every-20-version snapshot policy intact) |

R-04 also touches `use-workbench.ts` (SaveStatus) — not on the danger list but data-safety-critical, so M2-T02r is a full RED characterization of the four-state SaveStatus (WORKS-WELL #3, #14 preserved) before adding `conflict`.

---

## Preservation coverage (assessment.md WORKS-WELL 17 — binding)

Each affected task carries a `preserve:` line; its verify must not regress the asset. Cross-reference:

| WORKS-WELL asset | Guarded in task(s) |
|------------------|--------------------|
| #1 three-theme token trunk | M3-T05 (add tokens only, don't touch trunk) |
| #2 ConfirmDialog variant=danger | M2-T04 (reuse for restore confirm) |
| #3 SaveStatus four states | M2-T01/T02 (extend to conflict, don't break four) |
| #7 nginx `/_next/static/` immutable cache | M1-T01 (gzip is additive, don't touch cache block) |
| #8 reduced-motion | M4-T01/T02/T03 (a11y additions don't regress vestibular) |
| #10 dnd-kit KeyboardSensor | M4-T03 (APG tabs don't break existing dnd keyboard path) |
| #11 SSE progressive render | M1-T05 (abort doesn't break placeholder→append→done) |
| #14 autosave snapshot-clear (in-flight protection) | M2-T01/T02 (optimistic lock builds ON this) |
| #16 modal semantic skeleton (role=dialog/aria-modal/aria-labelledby/Esc) | M4-T02 (add focus mgmt only, keep skeleton) |
| #17 form role=alert (12 sites) + Input label binding | M4-T01 (add aria-describedby/aria-invalid, keep role=alert) |
| #5 version compound index (noteId+version) | M3-T04 (don't touch existing index) |
| #4 Konva dynamic import + memo + selector | M3-T02 (parallelization keeps correct pattern) |

---

## Model-routing summary (final authority: task-planner)

Constitution default = sonnet (implementer). haiku = mechanical/single-file config or docs; opus = cross-layer contract + irreversible-data judgment. spec-delta model tags adopted as-is EXCEPT the routing is applied per-TASK (RED vs GREEN can differ):

- **haiku GREEN** (mechanical, low-judgment): M1-T01 (nginx one-block), M1-T02 (config flags), M1-T03 (string→i18n key swap, keys mostly exist), M1-T04 (add debounce util), M1-T06 (nav-visibility guard). Rationale: single-file, no cross-layer contract, external oracle (curl/build/vitest) fully decides.
- **sonnet GREEN** (standard impl, most tasks): all M2 except R-04, all M3, all M4, plus M1-T05 (SSE abort — touches lib + hook, control-flow judgment; upgraded from the S/haiku hint because AbortSignal wiring across `api-stream.ts`+`use-chat.ts`+timeout+error-state is control-flow-sensitive and preservation-critical for WW#11 — one-line override justification).
- **opus GREEN** (R-04 only): M2-T01 (BE 409 contract) + M2-T02 (FE conflict state). Rationale (spec-delta): cross-layer conflict semantics + irreversible-data-loss judgment; the only requirement where a wrong call silently destroys user work.
- **RED tasks → test-engineer (sonnet)** by charter, regardless of the paired GREEN model. Danger-zone characterization RED (M3-T05r/T08r, M3-T04r) stay sonnet (characterization is standard test authoring, not judgment-heavy).
- **code-reviewer (opus)** reviews every milestone's full diff vs spec (cross-size decorrelation: opus reviews sonnet/haiku output).

Override log (spec-tag → final): R-09 tag `sonnet` kept (spec already sonnet; the "P1 速贏/S" note does not imply haiku). R-06/R-12/R-17/R-18/R-21 tag `haiku` kept. R-04 tag `opus` kept. All other reqs tag `sonnet` kept. Only genuine deviation from a literal reading: none downgraded; M1-T05 confirmed at sonnet matches its spec tag.

---

## Execution order (topological, wave=1)

M1 (T01→T02→T03r→T03→T04r→T04→T05r→T05→T06r→T06) → **GATE M1** → M2 (T01r→T01→T02r→T02→T03r→T03→T04r→T04→T05r→T05, per-req gates) → **GATE M2** → M3 (T01r→T01→…→T08r→T08) → **GATE M3 (perf UAT)** → M4 (T01r→T01→T02r→T02→T03r→T03) → **GATE M4 (AT UAT)** → ship-and-learn.

Skippable-on-failure (pipeline continues if it fails, logged): M1-T06 (numerology nav, P3 cosmetic-consistency), M1-T02 docker-limits sub-item (P3). Everything else is pipeline-blocking within its milestone. Each milestone's internal task order + the one-line dependency reason are stated in that milestone's plan file.
