# Codebase Map — cddn @ 0eaad496cd1ee7bb1d47ff8573ff3cf23e953032 (2026-07-09)
## Freshness
HEAD: `0eaad496cd1ee7bb1d47ff8573ff3cf23e953032` (2026-07-09 20:23:35 +0800)
Drift check: `git -C /Users/wow/wrk/side_proj/cddn diff --stat 0eaad496..HEAD | tail -1`

---

## Layout
```
cddn/                          # npm workspaces monorepo root
├── packages/
│   ├── frontend/              # Next.js 14 app (React 18, Tailwind 4)
│   │   ├── src/
│   │   │   ├── app/           # Next.js App Router
│   │   │   │   ├── (app)/     # auth-gated layout group
│   │   │   │   ├── (auth)/    # login/register/google-callback
│   │   │   │   └── (public)/  # unauthenticated share viewer
│   │   │   ├── features/      # 16 feature slices (see Frontend section)
│   │   │   ├── components/    # shared UI primitives (ui/, layout/)
│   │   │   ├── lib/           # api-client, api-stream, feature/theme stores, hooks
│   │   │   ├── i18n/          # next-intl request config
│   │   │   └── types/         # local TS declarations
│   │   ├── messages/          # en.json + zh-Hant.json
│   │   └── public/            # assets, fonts, images, worklets/pcm-processor.js
│   ├── backend/               # NestJS 10 API (MongoDB/Mongoose)
│   │   ├── src/               # 12 modules (see Backend section)
│   │   └── test/              # 10 e2e spec files (Jest + supertest + mongo-memory-server)
│   └── shared/                # @cddn/shared — types only, compiled to dist/
│       └── src/types/         # 14 type files (note, canvas, user, auth, sharing…)
├── nginx/                     # nginx.conf + nginx-init.conf (prod SSL/proxy)
├── scripts/                   # one-off migration/seed/admin TS scripts
├── e2e/                       # placeholder (.gitkeep only — empty)
├── docker-compose.yml         # dev: frontend+backend+mongodb+minio+minio-init
├── docker-compose.prod.yml    # prod: adds nginx + TLS
├── Dockerfile.frontend        # Next.js standalone build
├── Dockerfile.backend         # NestJS dist build
└── Makefile                   # convenience targets
```

---

## Stack & Build

| Layer | Tech | Version |
|-------|------|---------|
| Frontend | Next.js + React | 14.2 / 18.3 |
| Styling | Tailwind CSS | 4.x (PostCSS plugin) |
| State | Zustand | 4.5 |
| Rich text | Tiptap | 2.27 |
| Canvas | Konva / react-konva | 9.3 / 18.2 |
| Animation | framer-motion | 12.x |
| i18n | next-intl | 4.8 (en + zh-Hant) |
| DnD | @dnd-kit/core+sortable | 6.3 / 10.0 |
| PDF | jspdf | 2.5.2 |
| ASR | Azure Cognitive Speech SDK (browser) | via pcm-processor.js AudioWorklet |
| Backend | NestJS | 10.3 |
| DB | MongoDB 7 (Mongoose 8) | — |
| Auth | JWT (access 24h / refresh 30d) + Google OAuth2 + bcrypt | — |
| AI | OpenAI SDK (gpt-4o) + Azure TTS | 4.x |
| File storage | AWS S3 SDK → MinIO (dev) | — |
| WS | @nestjs/websockets (ws) | — |

**Commands (exact):**
```
# Root
npm run dev              # all workspaces
npm run dev:frontend     # Next.js dev server :3000
npm run dev:backend      # NestJS watch :3001
npm run build            # all workspaces
npm run test             # all workspaces
npm run lint             # all workspaces
npm run format:check     # prettier check packages/*/src/**

# Frontend-only
npm run test -w packages/frontend          # vitest run
npm run test:coverage -w packages/frontend # vitest --coverage
npm run type-check -w packages/frontend    # tsc --noEmit
npm run lint -w packages/frontend          # next lint

# Backend-only
npm run test -w packages/backend           # jest (unit, rootDir=src, *.spec.ts)
npm run test:e2e -w packages/backend       # jest jest-e2e.json (integration)
npm run type-check -w packages/backend     # tsc --noEmit
```

---

## Entry Points

| Entry | Path |
|-------|------|
| Frontend root | `packages/frontend/src/app/layout.tsx` (root layout, locale provider) |
| Backend main | `packages/backend/src/main.ts` |
| API prefix | `/api` (NestJS global prefix; proxied by Next.js rewrites + nginx) |
| WS endpoint | `/ws` (proxied by nginx) |
| NestJS module root | `packages/backend/src/app.module.ts` |
| next.config.js | `packages/frontend/next.config.js` (next-intl, standalone output, Konva externals) |

**Route groups (Next.js App Router):**
- `(app)/` — authenticated shell via `(app)/layout.tsx`
- `(auth)/` — login, register, google/callback
- `(public)/` — `/share/[token]` (no auth required)

---

## Frontend: Routes & Features

**Page routes:**
| Route | File | Feature |
|-------|------|---------|
| `/` | `app/page.tsx` | Marketing landing |
| `/dashboard` | `(app)/dashboard/page.tsx` | Notes list |
| `/workbench/[id]` | `(app)/workbench/[id]/page.tsx` | Main editor (chess board + notes) |
| `/clients` | `(app)/clients/page.tsx` | Client roster |
| `/clients/[id]` | `(app)/clients/[id]/page.tsx` | Client detail |
| `/config` | `(app)/config/page.tsx` | Config items tree |
| `/prompts` | `(app)/prompts/page.tsx` | AI prompt management |
| `/settings` | `(app)/settings/page.tsx` | User profile/password/Google link |
| `/system-settings` | `(app)/system-settings/page.tsx` | Admin: feature flags, site settings |
| `/users` | `(app)/users/page.tsx` | Admin: user management |
| `/shared` | `(app)/shared/page.tsx` | Shared-with-me list |
| `/shared/[id]` | `(app)/shared/[id]/page.tsx` | Shared note viewer |
| `/numerology-test` | `(app)/numerology-test/page.tsx` | Nine-star numerology calculator |
| `/share/[token]` | `(public)/share/[token]/page.tsx` | Public share link viewer |
| `/auth/login` | `(auth)/auth/login/page.tsx` | Login form |
| `/auth/register` | `(auth)/auth/register/page.tsx` | Register form |
| `/auth/google/callback` | `(auth)/auth/google/callback/page.tsx` | OAuth callback handler |

**Feature slices** (`src/features/{name}/` → components/, hooks/, store/, lib/, __tests__/):
`auth`, `asr`, `canvas`, `clients`, `config-items`, `dashboard`, `marketing`, `notes`, `numerology`, `prompts`, `settings`, `sharing`, `system-settings`, `version-history`, `workbench`

**State management:** Zustand stores per feature (canvas-store.ts uses command-pattern undo/redo; auth-store.ts; lib/feature-store.ts for feature flags; lib/theme-store.ts). Exemplar: `packages/frontend/src/features/canvas/store/canvas-store.ts`.

**Styling:** Tailwind CSS 4 via PostCSS. No CSS-in-JS. globals.css in app/. Custom components in `components/ui/`.

**i18n:** `next-intl` with 22 namespaces in `messages/en.json` + `messages/zh-Hant.json`. UI copy is bilingual (zh-Hant primary).

---

## Backend: API Endpoints

All routes prefixed `/api`. JWT guard on all except auth + public share endpoints.

| Controller | Endpoints |
|------------|-----------|
| `auth` | POST /register, POST /login, POST /refresh, GET /google, GET /google/callback |
| `users` | GET /masters, GET /me, PATCH /me, PATCH /me/password, GET /search, PATCH /:id/role, POST /:id/claim, DELETE /:id/claim, GET /:id/divination-profile |
| `notes` | GET /, GET /trash, GET /destiny-boards, POST /, GET /:id, PATCH /:id, DELETE /:id, POST /:id/restore, POST /:id/link-client, DELETE /:id/link-client |
| `notes/:id/versions` | GET /, POST /, POST /compare, GET /:version, POST /:version/restore |
| `clients` | GET /, GET /:id, POST /, PATCH /:id, DELETE /:id |
| `config-items` | GET /tree, GET /tree/admin, PUT /categories/reorder, POST /categories, PATCH /categories/:id, DELETE /categories/:id, PUT /sections/:categoryId/reorder, POST /sections, PATCH /sections/:id, DELETE /sections/:id, PUT /items/:sectionId/reorder, POST /items, PATCH /items/:id, DELETE /items/:id |
| `prompts` | GET /, POST /, POST /:id/apply, GET /:id, PATCH /:id, DELETE /:id, POST /:id/execute, GET /:id/chat, POST /:id/chat, POST /:id/chat/stream (SSE), DELETE /:id/chat |
| `sharing/notes` | GET /shared-with-me, GET /shared-with-me/:id, POST /:id/share, DELETE /:id/share/:userId, GET /:id/shared-users, POST /:id/share-links, GET /:id/share-links |
| `sharing/share-links` | DELETE /:token, GET /:token |
| `audio` | POST /upload |
| `backup` | GET /stats, GET /export, POST /import |
| `system-settings` | GET /features, GET /, PATCH / |

**Data layer:** MongoDB 7 via Mongoose 8. Schema files in each module's `schemas/` subdirectory. No explicit migrations — `scripts/` has one-off migration TS files run manually.

**Auth:** JWT (passport-jwt) + Google OAuth2 (passport-google-oauth20). Tokens in Authorization header; Google callback passes tokens in URL fragment.

---

## Shared Package (`@cddn/shared`)

Types only — no runtime logic except canvas position validator. Consumed by both frontend and backend. Files: `note.ts`, `canvas.ts`, `user.ts`, `auth.ts`, `client.ts`, `config-item.ts`, `prompt.ts`, `sharing.ts`, `note-version.ts`, `numerology.ts`, `system-settings.ts`, `backup.ts`, `api.ts`.

---

## Deploy Topology

**Dev:** `docker-compose.yml` — 5 services: frontend (:3000), backend (:3001), mongodb (:27017 loopback), minio (:9000/:9001 loopback), minio-init. Frontend proxies `/api` → backend via next.config.js rewrite.

**Prod:** `docker-compose.prod.yml` adds nginx (SSL termination, Let's Encrypt). Nginx upstreams: frontend (:3000), backend (:3001). Routes: `/api/*` → backend, `/ws` → backend (WS upgrade), `/_next/static/` → frontend with caching headers, `/` → frontend.

**Frontend build:** Next.js `output: 'standalone'` in `Dockerfile.frontend`.

---

## Test Surface

| Workspace | Framework | Test files | Notes |
|-----------|-----------|-----------|-------|
| frontend | Vitest + @testing-library/react | 38 files | Unit + hook tests; no e2e (e2e/ dir is empty) |
| backend (unit) | Jest + ts-jest | 3 spec files (auth, notes, versioning service) | Most modules have no unit tests |
| backend (e2e) | Jest + supertest + mongodb-memory-server | 10 e2e files (auth, notes, versioning, sharing, users, prompts, audio, backup, system-settings) | Good coverage of HTTP contract |
| shared | none | 0 | Types only; no test runner configured |

**Untested frontend features:** `asr` (AudioWorklet hooks), `clients`, `config-items`, `marketing`, `notes` (components), `settings` (components only; hooks tested). No component-level integration tests for workbench or canvas components despite their size.

---

## Danger Zones

| Area | Risk |
|------|------|
| `packages/backend/dist/` | Generated — never edit |
| `packages/shared/dist/` | Generated — never edit |
| `packages/frontend/.next/` | Generated — never edit |
| `packages/frontend/src/features/settings/components/profile-settings.tsx` | 603 lines — largest file; no tests for this component |
| `packages/frontend/src/features/canvas/components/full-board-preview.tsx` | 591 lines — no component test |
| `packages/frontend/src/features/workbench/components/note-block-item.tsx` | 504 lines — no component test |
| `packages/frontend/src/features/workbench/components/workbench-layout.tsx` | 428 lines — orchestrates canvas+workbench; no test |
| `packages/backend/src/users/users.service.ts` | 458 lines — no unit spec (only e2e) |
| `packages/backend/src/backup/backup.service.ts` | 448 lines — no unit spec |
| `packages/backend/src/versioning/versioning.service.ts` | 318 lines; JSON-patch `Promise.all` on line 178 (parallel fetch pattern) |
| `scripts/` | Manual one-off DB migrations — no rollback mechanism |
| `e2e/` | Declared but empty — no end-to-end browser tests |
| Backend: most modules | Only `auth`, `notes`, `versioning` have unit specs; `clients`, `config-items`, `prompts`, `sharing`, `audio`, `backup`, `system-settings` have e2e only or nothing |
