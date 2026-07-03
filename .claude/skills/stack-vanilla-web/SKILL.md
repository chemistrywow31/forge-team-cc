---
name: stack-vanilla-web
description: Plain JS/HTML/CSS conventions — no-framework structure, progressive enhancement, DOM testing. Use for static sites or vanilla JS tasks.
---
# Vanilla web (no framework)

## Structure
- ES modules (`type="module"`), one concern per file; no bundler unless
  repo has one — if present, match it (Vite likely).
- HTML first: semantic elements, forms that work without JS
  (progressive enhancement), then enhance via
  `document.querySelector` + event delegation on stable [data-*] hooks
  — never class-based selectors for behavior.
- State: module-scope objects + custom events (`element.dispatchEvent`)
  for cross-module signals; no global mutable soup on window.
- CSS: custom properties for theming; layers/BEM-ish naming consistent
  with repo; no !important chains.

## Testing
- Vitest + jsdom (or repo's runner) for logic; Playwright for the 2-3
  critical user flows; assert DOM outcomes, not internals.
- Verify: `npx vitest run {file}` · `npx playwright test` ·
  `npx eslint . && npx tsc --noEmit` (if TS/JSDoc types present).

## Local-model guardrails
- No frameworks/libraries introduced without an ADR-lite entry —
  "adding React" is a design decision, not a task step.
- Browser APIs: feature-detect, don't UA-sniff. Fetch wrappers handle
  non-2xx explicitly.
references/: dom-patterns.md, a11y-checklist.md
