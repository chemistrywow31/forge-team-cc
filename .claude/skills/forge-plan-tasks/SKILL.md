---
name: forge-plan-tasks
description: Write plans of XML tasks sized to one implementer dispatch, with mandatory verify commands. Use in the plan phase after spec approval.
---
# Plan authoring

## Plan file template (.forge/changes/{change}/plan/plan-NN.md)
# Plan {NN}: {change-name} — {short scope}
Sizing: ONE implementer dispatch | Tasks: {n} (2-5) | Wave: 1
Depends on: plan-{NN-1} | Requirements: R1, R3

<task id="T1" files="src/a.go, src/a_test.go" skippable="false">
  <objective>{one sentence, testable}</objective>
  <context>R1; design.md §{sec}; test-cases TC-3</context>
  <steps>1. RED: write failing test for TC-3  2. {concrete}  (≤6)</steps>
  <verify>go test ./src/... -run TestA && golangci-lint run src/</verify>
  <done>R1 scenario passes; commit `feat(a): {summary} (T1)`</done>
</task>

## Hard rules
- 2-5 tasks per plan = ONE implementer dispatch (~1-2h of focused work);
  ≤8 files per task; exact paths (mark NEW for creates; include the
  task's test files); no "relevant files" — you decide now, by reading
  the map.
- <verify> is a runnable command producing pass/fail. "Manually check" is
  not a verify. No verify = invalid task.
- standard lane: step 1 of every impl task is the RED step (the
  implementer writes the failing test; name the TC ids). large lane:
  pair each impl task with a preceding T{n}r RED task for test-engineer.
- One refactor OR one feature per task, never both (revert safety).
- Overflow -> next plan file, never a 6th task.
- List task order + dependency reason in one line each.

## Format note
Task blocks are CONVENTION pseudo-XML, parsed by LLMs and pattern-matching
scripts — never by a strict XML parser. Write `&&`, quotes, and redirects
inside <verify> literally; do not escape.
