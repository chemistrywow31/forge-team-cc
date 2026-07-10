# findings — cddn-ux-optimization / phase-3-plan

> Attribution: authored by task-planner (subagent, model opus, agentId ad66671b118c75d37),
> dispatched by conductor 2026-07-10, change cddn-ux-optimization phase-3-plan.
> Harness blocks subagent writes of findings-named files; returned as text and persisted
> verbatim by conductor per dispatch-hygiene.md Findings Persistence Procedure.

Plans written: `.forge/changes/cddn-ux-optimization/plan/{roadmap,m1-quick-wins,m2-data-safety-core-ux,m3-perf,m4-a11y}.md`. Worklog: phase-3-plan/{references,decisions}.md.

Structure: 19 in-scope reqs → 4 milestones. Each milestone .md is internally segmented into ≤3-task Plan-blocks (each block a self-contained ≤50%-budget unit; dispatch one block per implementer). M1=6 tasks(+RED), M2=10, M3=16, M4=6.

Path fidelity: every cddn path Glob/Read-verified at HEAD 0eaad496. Read the load-bearing sites — key facts baked into tasks: `use-workbench.ts:7` SaveStatus 4-enum + `:105/:161` PATCH sites + `:112/:167` version-coupling (R-04/R-08); `notes.service.ts:167` `$set` (R-04 409) + `:62` `$regex` (R-05 `$text`); `side-panel.tsx:280-282` commented Versions tab (R-01); `version-timeline.tsx:35/41/84/82` hardcoded EN + immediate restore (R-12/R-02); `workbench-header.tsx:89-91/146` hardcoded colors + desktop-only save status (R-19/R-04/R-11). Test conventions verified (component `components/__tests__`, feature `features/{f}/__tests__`, BE unit `src/{m}/*.service.spec.ts`, BE e2e `test/{m}.e2e-spec.ts`).

Routing (final authority exercised): haiku=M1-T01/02/03/04/06; opus=R-04 both halves (M2-T01/T02); sonnet=rest. One override justified inline: R-09 (M1-T05) held at sonnet not haiku (AbortSignal control-flow + WW#11).

Danger zones covered by characterization-RED-first: profile-settings→M3-T05r, workbench-layout/side-panel→M3-T08r, versioning→M3-T04r (pins §8 snapshot cadence as GREEN baseline). R-04 use-workbench gets 4-state characterization in M2-T02r.

EC-3 honesty: all quantitative SLAs (<300ms/<3s/<500ms) are `[oracle: UAT]` + SKIP rows expiring at UAT — no faked unit assertions. Every task has a runnable `npm run test/test:e2e/type-check/build` or `curl -I` verify.

Two items flagged for plan-checker/conductor: (1) M1-T06 nav-entry file is app-shell.tsx per map but implementer must confirm vs bottom-nav-bar.tsx (≤1 file either way; noted in-task). (2) side-panel.tsx is touched by M2-T03, M3-T06, M3-T08, M4-T03 across milestones — each later task carries a "re-read before editing" note; sequential wave=1 makes this safe. Next: plan-checker (opus, ≤3 iter) → plan HUMAN GATE.

STATUS: DONE
