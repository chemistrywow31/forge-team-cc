---
name: forge-debug
description: Recovery-mode protocol for a fresh implementer respawn after 3 strikes — reproduce, evidence, ranked hypotheses, minimal fix.
---
# Recovery protocol (fresh context, loaded on respawn)

## Non-negotiable order
1 REPRODUCE — run the exact failing command. No repro → NEEDS_CONTEXT (report what
  you ran). Never fix blind.
2 EVIDENCE — failure tail, logs, `git log -3` on failing paths, last green commit
  (`git bisect` if cheap). Write what you SEE, not what you suspect.
3 HYPOTHESES — ≤3, ranked by likelihood × probe cost. Each: "if true, {probe} will
  show {sign}".
4 PROBE — one at a time, cheapest first. A probe is an observation (log line, single
  test, value inspect), not a fix attempt.
5 FIX — confirmed cause only; smallest change; rerun original failure + full
  <verify>; commit `fix({scope}): {root cause} (T{n})`.
6 LOG — worklog debug-log.md: symptom → hypotheses → evidence → cause → fix.

## Classic pipeline causes (check early)
- Upstream claim without action: a prior agent SAID it edited/ran but didn't
  (check git diff/history).
- Partial read: file was read truncated; re-read with offset/limit.
- Stale state: HANDOFF/plan references a path refactored mid-change.

## Strike rule
3 hypotheses exhausted → BLOCKED four-part report (symptom / tried+evidence /
state incl. last-good commit / suggested next probes). No round 4. No shotgun edits.
Never fix by deleting or weakening the failing test.
