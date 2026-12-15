---
name: stack-react-next
description: React/Next.js conventions — App Router, server/client boundaries, state, fast targeted Vitest/Playwright verify. Use for any React or Next.js task.
---
# React / Next.js

## Defaults (repo wins on conflict — check `CODEBASE.md`)
- Next.js App Router: Server Components by default; `"use client"` only at interactivity
  leaves. Fetch data on the server; avoid client waterfalls on first render.
- State: server state via the repo's query library (TanStack Query/SWR); local UI state in
  `useState`/`useReducer`; global store only when ≥3 unrelated components share state.
  Never mirror server data into a global store.
- Forms: schema validation (`zod` or repo's pick) at the boundary; always re-validate in
  server actions / API handlers.
- Errors: `error.tsx` per route group, `loading.tsx` for suspense; never swallow errors.
- Styling & imports: match the repo's system and neighbor import style; never hand-edit
  framework-generated files.

## Testing & Verify
- Unit/component: Vitest + React Testing Library — assert user-visible behavior (roles,
  text), not internal state or CSS classes. Focus on main flows and primary failure states.
- E2E: Playwright for critical user flows only (auth, checkout, irreversible actions).
- Fast targeted verify: `pnpm test -- --run {file}` · `pnpm exec playwright test {spec}`
  (when E2E touched) · `pnpm exec tsc --noEmit`.
