---
name: stack-vanilla-web
description: Plain JS/HTML/CSS conventions — semantic HTML, progressive enhancement, fast targeted DOM testing. Use for static sites or vanilla JS tasks.
---
# Vanilla Web (no framework)

## Structure
- ES modules (`type="module"`), one concern per file; match the repo's bundler (e.g. Vite)
  or keep bundler-free if the repo has none. Do not introduce a framework without approval.
- HTML first: semantic elements and working forms (progressive enhancement), then enhance
  via `document.querySelector` + event delegation on stable `[data-*]` attributes (never
  rely on styling class names for behavior).
- State: module-scope state + `CustomEvent` for cross-module signals; avoid `window`
  globals. Feature-detect browser APIs; handle non-2xx `fetch` responses explicitly.
- CSS: custom properties for theming; match repo naming; avoid `!important` chains.

## Testing & Verify
- Vitest + jsdom (or repo's runner) for logic/DOM behavior; Playwright for critical user
  flows only. Assert DOM outcomes for main flows and primary failure paths.
- Fast targeted verify: `npx vitest run {file}` · `npx playwright test {spec}` (only when
  critical flow touched) · `npx eslint {files}`.
