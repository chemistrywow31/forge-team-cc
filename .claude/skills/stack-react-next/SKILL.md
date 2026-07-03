---
name: stack-react-next
description: React/Next.js conventions — App Router, server/client components, state, testing with Vitest/RTL/Playwright. Use for any React or Next.js task.
---
# React / Next.js

## Defaults (override only if repo differs — check codebase-map)
- Next.js App Router; Server Components by default, `"use client"` only
  at interactivity leaves. Data fetching on the server; no client
  waterfalls for first render.
- State: server state via query lib (TanStack Query/SWR — match repo);
  local UI state = useState/useReducer; global client state only when
  ≥3 unrelated components share it (then Zustand/repo's pick). Never
  mirror server data into a global store.
- Forms: controlled + schema validation (zod/repo's pick) at the
  boundary; server actions validate AGAIN server-side.
- Errors: error.tsx boundaries per route group; loading.tsx for
  suspense; never swallow — surface + log.
- Styling: match repo (Tailwind/CSS modules); no new styling system.

## Testing (test-engineer + implementer)
- Unit/component: Vitest + React Testing Library — assert user-visible
  behavior (roles, text), never implementation (state values, classes).
- E2E: Playwright for gate-critical flows only (login, checkout-class);
  keep <10 E2E specs per app; the pyramid is real.
- Verify commands: `pnpm test -- --run {file}` unit · `pnpm exec
  playwright test {spec}` e2e · `pnpm lint && pnpm exec tsc --noEmit`.

## Local-model guardrails
- Never hand-write files the framework generates (route types, etc.).
- Import paths: copy style from neighbor file (alias vs relative).
- Hydration errors = server/client divergence: check Date/random/locale
  first.
references/: app-router-patterns.md, rsc-decision-tree.md, testing-recipes.md
