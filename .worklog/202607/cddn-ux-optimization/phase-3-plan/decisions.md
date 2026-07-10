# decisions — cddn-ux-optimization / phase-3-plan

Planning decisions with rationale, rejected alternatives, and traces to references.md / phase-2 decisions. Deliverables live at `.forge/changes/cddn-ux-optimization/plan/` (roadmap.md + m1..m4). This file is evidence only.

## D-P1 — one plan FILE per milestone, internally segmented into ≤3-task Plan-blocks
- **Decision**: emit `roadmap.md` + four milestone files (m1-quick-wins, m2-data-safety-core-ux, m3-perf, m4-a11y). Because M2 (10 tasks) and M3 (16 tasks) exceed the forge-plan-tasks "2-3 tasks per plan" rule, each milestone file is internally divided into Plan-blocks A/B/C(/D), each block ≤3 tasks and each block a self-contained ≤50%-implementer-budget unit an executor runs without loading sibling blocks.
- **Rationale**: the dispatch requested one plan file per milestone (outputs list), but forge-plan-tasks caps a plan at 3 tasks and forbids a 4th (overflow → next plan file). The Plan-block segmentation reconciles both: the milestone file is the unit of gate/roadmap accounting; the block is the unit of execution budget. An implementer is dispatched one block at a time.
- **Alternatives rejected**: (a) one flat file with 16 tasks (M3) → violates the 3-task cap and blows the 50% budget; (b) 30+ separate plan-NN files → loses the milestone/gate structure the design.md milestone table and per-req M2 gates depend on.
- **Trace**: references forge-plan-tasks hard rules; design.md milestone table; dispatch outputs list.

## D-P2 — RED-pairing: every behavior-changing task gets Tnr (test-engineer) first; infra/config tasks do not
- **Decision**: all 19 requirements' GREEN tasks are preceded by a test-engineer RED task, EXCEPT M1-T01 (nginx gzip) and M1-T02 (font/docker/maxPoolSize), whose external oracle is `curl -I` Content-Encoding / `npm run build` + head-link inspection.
- **Rationale**: forge-plan-tasks "pair every impl task with its RED task on medium/large". Infra/config tasks change no application logic a Vitest/Jest unit could assert; a curl/build oracle IS an external oracle (EC-3), so a fabricated unit test would add nothing and risk a green-light illusion. Dispatch explicitly permits "pure config/infra tasks may be hooks+verify only".
- **Alternatives rejected**: (a) RED-pair the infra tasks anyway → no meaningful unit assertion exists for "gzip header present" at the code layer; (b) skip RED on some cheap behavior tasks (R-06/R-12) → they DO have assertable behavior (fetch count, rendered copy), so RED is real there.
- **Trace**: references forge-plan-tasks; execution-contract EC-3; dispatch constraints (RED-first marker).

## D-P3 — danger-zone characterization-RED before every change to profile-settings / workbench-layout / versioning
- **Decision**: R-19 (profile-settings 603) → M3-T05r characterizes current error render first; R-11 (workbench-layout 428 / side-panel) → M3-T08r characterizes current tab-switch/mount first; R-08 BE (versioning 318) → M3-T04r pins the current version-sequence + §8 every-20-version snapshot cadence first (that characterization stays GREEN as a baseline lock while the config-cache RED drives the change).
- **Rationale**: dispatch danger-zones clause is binding — these files are large and untested, so a change without a behavior lock risks silent regression. Characterization tests make the change provably non-regressing (the pinned behavior must survive).
- **Alternatives rejected**: (a) change with only the new-behavior RED → no guard on the 600/400/300 lines of existing behavior; (b) refuse to touch danger zones → the requirements (R-19/R-11/R-08) are in scope and unavoidable.
- **Trace**: references codebase-map Danger Zones; dispatch danger-zone constraint; design.md risks row 1.

## D-P4 — R-04 split into a backend task and a frontend task, both routed opus
- **Decision**: R-04 (autosave optimistic lock) = M2-T01 (backend 409 contract on notes.service/DTO/controller) + M2-T02 (frontend conflict SaveStatus), never merged; both GREEN tasks route to opus.
- **Rationale**: dispatch "frontend and backend work = separate tasks, never merged". spec-delta tags R-04 opus (cross-layer conflict semantics + irreversible-data judgment) — the only requirement where a wrong call silently destroys user work (assessment T3 CRITICAL). Both halves carry that judgment weight, so both are opus; the RED tasks stay test-engineer(sonnet) per charter.
- **Alternatives rejected**: (a) one R-04 task touching both packages → violates FE/BE split + exceeds ≤5-file/one-concern; (b) downgrade the FE half to sonnet → the conflict-state UX decision (never wipe pending edits) is the data-safety judgment, keep opus.
- **Trace**: references use-workbench.ts:7/105/161, notes.service.ts:167; dispatch FE/BE-split + model constraints; spec-delta R-04; phase-2 D-14.

## D-P5 — quantitative SLAs kept as [oracle: UAT], never a faked unit assertion
- **Decision**: R-05 <300ms, R-07 <3s, R-08 <500ms rebuild are recorded in each task's <verify> as [oracle: UAT] and added to test-cases.md as SKIP rows with "expires at UAT". The structural change (index present / $text used / parallel dispatch / cache hit) IS unit/e2e-asserted; the latency is not.
- **Rationale**: phase-2 D-16 + EC-3 — mongo-memory-server latency ≠ production; asserting a millisecond threshold on it is a green-light illusion. Honest oracle labeling beats fake coverage.
- **Alternatives rejected**: write the SLA as a unit assertion (e.g. `expect(ms).toBeLessThan(300)`) → forbidden by D-16; would pass meaninglessly under mongo-memory-server.
- **Trace**: references design.md verify-oracle table + D-16; execution-contract EC-3; dispatch constraint (quantitative SLAs stay [oracle: UAT]).

## D-P6 — model routing: haiku for 5 mechanical M1 tasks, opus for R-04 only, sonnet elsewhere; one override
- **Decision**: haiku GREEN for M1-T01/T02/T03/T04/T06 (single-file config or key-swap, external oracle fully decides). opus GREEN for M2-T01/T02 (R-04) only. sonnet for everything else. One override of the spec size-hint: M1-T05 (R-09 SSE abort) kept at sonnet (its spec tag is already sonnet; the S/速贏 note does not imply haiku) because AbortSignal + timeout + error-state wiring across api-stream.ts + use-chat.ts is control-flow-sensitive and WORKS-WELL #11-critical.
- **Rationale**: constitution default sonnet; owner directive routes by complexity (haiku mechanical / opus judgment-heavy). Adopts spec-delta tags per-task (RED vs GREEN can differ); RED tasks stay test-engineer(sonnet) by charter.
- **Alternatives rejected**: (a) all-sonnet → wastes the haiku lane on genuinely mechanical config; (b) route R-09 to haiku off the "速贏/S" hint → the control-flow + preservation risk warrants sonnet.
- **Trace**: references spec-delta model column; phase-2 D-14; HANDOFF model_routing_directive; roadmap.md routing table.

## D-P7 — gate rhythm mirrors design.md: M1 batch, M2 per-requirement, M3 perf-UAT, M4 AT-UAT
- **Decision**: M1 = one batch human gate; M2 = a human gate after each of R-04-BE/R-04-FE/R-01/R-02/R-03; M3 = one gate incl. perf UAT; M4 = one gate incl. AT/axe UAT. No milestone is blocked on an open question (OQ-1/2/3 all resolved in HANDOFF).
- **Rationale**: design.md milestone table + D-20260709-3 — data safety items are individually high-risk (per-req gate); quick wins are overnight-safe (single batch gate); perf/a11y SLAs need real measurement at their gate.
- **Alternatives rejected**: (a) single gate for all of M2 → a data-loss bug in R-04 must be caught before R-01/02/03 build on the same files; (b) per-req gates in M1 → over-gates low-risk mechanical changes, kills the overnight-batch benefit.
- **Trace**: references design.md milestone table + D-20260709-3; HANDOFF oq_resolutions; roadmap.md gate column.

## D-P8 — skippable-on-failure marking: M1-T06 (numerology nav) + M1-T02 docker-limits sub-item
- **Decision**: M1-T06/T06r marked skippable=true (P3 nav consistency, non-blocking); the docker-limits/maxPoolSize sub-items of M1-T02 are P3 and may be dropped if they destabilize compose (logged, continue). Everything else is pipeline-blocking within its milestone.
- **Rationale**: dispatch asks to mark tasks safely skippable on failure vs pipeline-blocking. R-21 is cosmetic nav consistency (assessment P3); a compose resource-limit tweak must never block a shipping batch.
- **Alternatives rejected**: mark data-safety/perf tasks skippable → never; those are the point of the change.
- **Trace**: references assessment priority (R-21 P3, R-18 docker P3); dispatch constraint (skippable marking).

## D-P9 — every referenced cddn path verified to exist before naming it in a task
- **Decision**: all frontend/backend/infra paths named in the plans were Glob/Read-confirmed present at cddn HEAD 0eaad496 this session (references.md "verified file paths"); test files marked NEW are the ones confirmed absent, placed per the verified test-convention (component `components/__tests__/*.test.tsx`, feature `features/{f}/__tests__/*.test.ts(x)`, backend unit `src/{m}/*.service.spec.ts`, backend e2e `test/{m}.e2e-spec.ts`).
- **Rationale**: dispatch — "verify file paths you reference actually exist before naming them"; forge-plan-tasks — no "the relevant files", the planner decides now by reading. One caveat recorded in M1-T06: the exact nav-entry file (app-shell.tsx vs bottom-nav-bar.tsx) is left for the implementer to confirm against the codebase-map line, as a ≤1-file edit either way.
- **Alternatives rejected**: name paths from the codebase-map alone → the map had modal/input/layout at paths a brace-glob missed; direct Read/Glob confirmed the true paths and test conventions.
- **Trace**: references.md verified-paths + test-conventions sections; dispatch inputs (verify paths); forge-plan-tasks exact-paths rule.
