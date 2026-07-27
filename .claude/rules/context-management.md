---
name: Context Management
description: Forge passes paths not content, returns status-contract replies, loads skills by path, and recovers via HANDOFF plus fresh agents
---

# Context Management

## Applicability

- Applies to: the conductor (dispatch discipline) and every dispatched subagent (return discipline).

## Rule Content

### Paths, Not Content

Every dispatch and every handoff passes file paths, never pasted file bodies (Operating Rule 2). The conductor must not inline spec-delta, plan, codebase-map, or worklog content into a dispatch; it passes the paths and the agent reads what it needs.

### Dispatch Must Carry Four Path Groups

Every Task dispatch uses the exact `<dispatch>` shape in CLAUDE.md and must include:
1. The change's worklog path (`.worklog/{yyyymm}/{change-name}/phase-{n}-{label}/`).
2. Upstream artifact paths the task depends on (spec-delta, plan, `codebase-map.md`).
3. The lane (quick/standard/large, spike noted if one ran) with a one-line reason.
4. Every required SKILL.md path per the skill-loading convention below.

### Skill Loading By Path (P3 Convention)

An agent body that says `Load forge-x` means, in this harness: `Read .claude/skills/forge-x/SKILL.md`. Subagents have no skill auto-loading, so the conductor lists every required path explicitly:
- `●`-skills (named in the agent's own Skills section): always include their SKILL.md paths in the dispatch `<inputs>`.
- `○`-skills (dispatch-dependent, e.g. stack skills): name them in `<constraints>` and include their paths only when the task needs them.
- Load at most 2 stack skills per dispatch; plan-checker loads zero stack skills; executors load only what the dispatch names.

### Return Format: The Status Contract

Every agent reply ends with `STATUS: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT` and stays at or under 500 characters plus that status line — verdict agents (plan-checker, code-reviewer) get 1500, because their output contracts carry mandatory evidence lines. Detail goes to worklog or artifact files; the reply carries paths and a summary. Never paste file bodies, diffs, or raw command output into a reply.

### Recovery: Fresh Agent Plus HANDOFF

On interruption or resume, continuation is always a fresh agent reading `.forge/state/HANDOFF.json` and verifying claimed commits via `git log` (git wins on conflict), then the latest phase worklog. Session resume-via-serialization — replaying prior conversation state instead of reading HANDOFF plus git — is forbidden.

## Violation Determination

- A dispatch inlines file content instead of passing a path → Violation.
- A dispatch omits the worklog path, the lane, or a required `●`-skill SKILL.md path → Violation.
- An agent reply exceeds its cap (500 characters, or 1500 for verdict agents) plus the STATUS line, or omits the STATUS line → Violation.
- An agent reply pastes a file body, diff, or raw tool output → Violation.
- A dispatch loads more than 2 stack skills, or sends stack skills to plan-checker → Violation.
- A resume reconstructs state from serialized conversation history instead of HANDOFF.json plus `git log` → Violation.

## Exceptions

- Quick-lane context under 200 words may be passed inline; the status contract still applies to the reply.
- A dispatch may raise a reply cap further only by stating the new limit explicitly in `<constraints>`.

Tradeoff: passing paths and reading them per agent costs one extra Read per referenced file versus inlining; it buys context isolation — each subagent starts fresh and the conductor's context accumulates only summaries, which is what keeps long changes resumable.
