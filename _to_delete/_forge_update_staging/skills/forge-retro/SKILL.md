---
name: forge-retro
description: On-demand retrospective (spec-analyst runs it) — wall-clock accounting, escaped defects, instinct capture. Recommended after high-risk or surprising changes.
---
# Retrospective

## Inputs to mine
Change folder (plan vs actual), worklog phases, debug-log.md, review verdicts,
HANDOFF trail, git log for the change.

## Wall-clock row (append to knowledge/wall-clock.md)
| change | projection | tasks | wall time | in-gate | executing | strikes | blocked | escaped |
`escaped` = defects found AFTER ship traced back to this change (from later bug
fixes / user reports) — the quality counterweight to the speed numbers. Trends over
≥3 changes drive tuning; single rows are anecdotes.

## Instinct format (knowledge/instincts.md — retro is its only writer)
- [I-{yyyymmdd}-{n}] (conf 0.4) WHEN {trigger} DO {action} — evidence: {path}
New instincts ≤0.5 · validated in a 2nd change → 0.8 + propose promotion (rule/skill/
hook edit) · never self-promote — human disposes · unvalidated after 5 changes →
propose deletion.

## Candidates
Repeated hook rejection (2+) · convention missing from the knowledge docs · prompt
miss (agent ignored X → X needs a format example) · review-vs-oracle catch
observations · wall-clock outliers with visible cause · any escaped defect (always
gets an instinct or a trigger-list proposal).

## Process deviations
Report worklog gaps, skipped confirmations, scope creep — neutral tone, file
evidence, no blame adjectives.
