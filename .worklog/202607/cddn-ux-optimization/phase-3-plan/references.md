# references — cddn-ux-optimization / phase-3-plan

Sources consulted while authoring the milestone plans. Every finding/decision in this phase traces to a line here.

## Forge deliverables (authoritative spec package)
- `.forge/changes/cddn-ux-optimization/spec-delta.md` — 21 reqs R-01..R-21 (+R-16 v2), each with RFC2119 keyword, theme, evidence file:line, scenario(s), priority, complexity{S|M|L}, model{haiku|sonnet|opus}, preservation note.
- `.forge/changes/cddn-ux-optimization/design.md` — approach per theme group A–G, proposed milestone table M1–M4, affected components, risks table, verify-oracle strategy table (real npm workspace commands), ADR-lite D-20260709-1..7.
- `.forge/changes/cddn-ux-optimization/assessment.md` — 14-theme diagnosis, priority matrix, WORKS-WELL 17-asset preservation list (binding), KU resolutions.
- `.worklog/202607/cddn-ux-optimization/phase-2-specify/decisions.md` — D-9..D-16 (theme grouping, conditional OQ handling, model-tag rationale, UAT-oracle honesty).
- `.forge/state/HANDOFF.json` — spec gate APPROVED 2026-07-10; `oq_resolutions` OQ-1..OQ-5 all adopted at recommended defaults; cddn target HEAD `0eaad496`.

## Skills loaded
- `.claude/skills/forge-plan-tasks/SKILL.md` — plan file template, hard rules (2-3 tasks/plan, ≤5 files/task, runnable <verify>, RED task Tnr precedes Tn, one feature-or-refactor per task, overflow→next plan file).
- `.claude/skills/forge-test-cases/SKILL.md` — RED-first lifecycle, every R-id ≥1 case before impl, assert observable behavior not internals, no line-% coverage.
- `.claude/skills/stack-react-next/SKILL.md` — RSC defaults, Vitest+RTL assert user-visible behavior, verify commands (repo uses npm workspaces not pnpm — codebase-map overrides).

## cddn codebase — verified file paths (Glob/Read this session, HEAD 0eaad496)
Confirmed to EXIST before naming in tasks:
- Frontend components: `packages/frontend/src/features/workbench/components/{side-panel.tsx,workbench-header.tsx,workbench-layout.tsx}`, `features/version-history/components/version-timeline.tsx`, `features/dashboard/components/dashboard-view.tsx`, `features/asr/components/{recording-panel.tsx,transcript-display.tsx}`, `features/prompts/components/chat-panel.tsx`, `features/settings/components/profile-settings.tsx`, `features/auth/components/login-form.tsx`, `features/notes/components/rich-text-editor.tsx`, `components/ui/{modal.tsx,input.tsx}`.
- Frontend hooks/lib: `features/workbench/hooks/use-workbench.ts`, `features/dashboard/hooks/use-notes.ts`, `features/prompts/hooks/use-chat.ts`, `features/asr/hooks/use-transcription.ts`, `lib/api-stream.ts`, `features/auth/lib/auth-guard.tsx`, `app/layout.tsx`, `app/(app)/numerology-test/page.tsx`, `messages/zh-Hant.json`.
- Backend: `packages/backend/src/notes/{notes.service.ts,notes.controller.ts,dto/update-note.dto.ts,schemas/note.schema.ts}`, `versioning/versioning.service.ts`, `config-items/config-items.service.ts`, `app.module.ts`.
- Infra: `nginx/nginx.conf`, `docker-compose.prod.yml`.

## cddn load-bearing code read (exact lines that shape tasks)
- `use-workbench.ts:7` `SaveStatus = 'saved'|'unsaved'|'saving'|'error'` (R-04 adds `'conflict'`). `:105`+`:161` two `apiPatch('/notes/:id')` sites. `:112`+`:167` version-commit coupling `apiPost('/notes/:id/versions')` after each save (R-08 decouple target). `:98-102` snapshot-then-clear pattern = WORKS-WELL #14 (preserve).
- `notes.service.ts:167-169` `findByIdAndUpdate(id,{$set:dto})` — R-04 409 landing; `update()` already does `findOne` at `:159`. `:62-64` `$regex` search — R-05 `$text` landing.
- `note.schema.ts:22` title prop; `:67-83` five compound indexes, none text — R-05 adds `NoteSchema.index({title:'text'})`.
- `update-note.dto.ts` — R-04 adds `expectedUpdatedAt?` (IsOptional/IsDateString).
- `notes.controller.ts:70-77` PATCH → UpdateNoteDto (R-04 wiring).
- `side-panel.tsx:280-282` commented Versions tab `// { id:'versions', label: t('versions') }`; tab list `:278-285`; panel `activeTab==='versions'` `:319+` (R-01 uncomment). Uses `useTranslations` `t()`.
- `version-timeline.tsx:35` `"Version History"`, `:41` `"No versions yet."`, `:84` `"Restore this version"` hardcoded EN (R-12). `:82` `onRestoreVersion(v.version)` fires immediately, no confirm (R-02 ConfirmDialog wrap).
- `workbench-header.tsx:89-91` hardcoded `bg-blue-500/15`/`bg-amber-500/15` note-type badge (R-19 token). `:146-147` `SAVE_STATUS_COLORS`/`SAVE_STATUS_KEYS` maps + `hidden lg:inline` desktop-only save status (R-04 conflict key/color; R-11 mobile visibility).

## cddn test conventions (verified — where RED tests land)
- Backend unit: `packages/backend/src/{module}/{name}.service.spec.ts` (Jest, rootDir=src). Existing: `notes.service.spec.ts`, `auth.service.spec.ts`, `versioning.service.spec.ts`.
- Backend e2e: `packages/backend/test/{module}.e2e-spec.ts` (Jest+supertest+mongodb-memory-server). Existing incl. `notes.e2e-spec.ts`, `versioning.e2e-spec.ts`.
- Frontend component/UI: `packages/frontend/src/components/__tests__/{name}.test.tsx` (Vitest+RTL). Existing incl. `modal.test.tsx`, `input.test.tsx`.
- Frontend feature: `packages/frontend/src/features/{feature}/__tests__/{name}.test.ts(x)`. Existing: `dashboard/__tests__/use-notes.test.ts`.

## Verify commands (from design.md verify-oracle table, cross-checked with codebase-map Commands block)
- Frontend: `npm run test -w packages/frontend` (vitest run), `npm run type-check -w packages/frontend`, `npm run lint -w packages/frontend`.
- Backend: `npm run test -w packages/backend` (jest unit), `npm run test:e2e -w packages/backend`, `npm run type-check -w packages/backend`.
- Infra/build: `npm run build`, `curl -I` for Content-Encoding.
- Quantitative SLA (<300ms/<3s/<500ms) + AT experience: `[oracle: UAT]` — never a faked unit assertion (D-16, EC-3).

## No established reference found
- No established reference found for a project-specific "characterization test" harness in cddn — RED characterization tests for danger-zone files (profile-settings 603 / workbench-layout 428 / versioning 318) use the standard Vitest/Jest conventions above; this is the planner's decision recorded in decisions.md.
