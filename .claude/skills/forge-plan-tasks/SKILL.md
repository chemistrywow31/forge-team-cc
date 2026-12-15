---
name: forge-plan-tasks
description: Write lean markdown task plans with exact file paths, fast targeted verify commands, and a 3-point sanity check.
---
# Plan authoring

## Plan template (`.forge/changes/{change}/plan.md`)
```markdown
# Plan: {change-name}
Projection: standard | high-risk · Tasks: {n} (2–5 per dispatch)

### T1 — {imperative summary}
- **Files**: `src/a.go`, `src/a_test.go` (mark `NEW` for new files)
- **Scope**: {observable outcome — main flow + primary failure path}
- **Verify**: `go test ./src -run TestA -count=1`
- **Commit**: `feat(a): {summary} (T1)`
```

## Rules
- **Sizing**: 2–5 tasks per implementer dispatch; ≤8 files per task; exact paths (never
  "relevant files"). Split large work into `plan-01.md`, `plan-02.md`.
- **Fast targeted `<verify>`**: every task has a concrete, runnable command producing
  pass/fail (prefer targeted test files/packages over full-repo sweeps during build).
  "Manually check" is not a verify.
- **Clean slices**: keep feature work and unrelated refactors in separate tasks; order
  dependencies topologically. Disjoint modules may run in parallel when safe.

## 3-point sanity check (state PASS/FAIL in one line before returning)
1. **Paths exist**: spot-check target paths via Glob/Read (mark new files `NEW`).
2. **Runnable verify**: every task has a fast, concrete command that tests the change.
3. **Scope match**: every task traces directly to the confirmed brief/spec (no gold-plating).
