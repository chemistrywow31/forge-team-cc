# AGENTS.md — Forge Engineering Harness (Factory v2 SSOT)

Single source of truth for all AI agents and unattended workers (Claude Code, Codex, CLI,
and Bot runners) operating in this repository. Harness-specific files (such as `CLAUDE.md`)
import this standard and add only runner-specific controls. Keep this template portable
(Pattern B): never hardcode machine- or user-specific paths.

## 1. Complexity Index (C0–C3) — Governs Testing, Review & Ceremony

Classify every change before editing and announce tier + one-line reason (any higher-tier
criterion upgrades the change; when unsure, pick the higher tier):

| Tier | Objective Criteria | Forge Mode | Testing (L2/L3) | Review (L5) |
|---|---|---|---|---|
| **C0 Trivial** | Docs/comments/copy/tiny CSS, ≤30 LOC & ≤2 files, no logic/API/config change | `fast` | CI green + author self-check | No independent review / Architect; CI green → merge |
| **C1 Small** | Scoped fix or small UI/API tweak in existing module, ≤200 LOC & ≤5 files, no schema/auth/cross-service | `fast` / `standard` | CI + affected happy-path smoke (+ RED regression test for bug fix) | 1 lightweight independent review (`HIGH`-only); no Architect |
| **C2 Medium** | Multi-file feature (>200 LOC or >5 files), new UI page/flow, new API endpoint, no core arch/high-risk data | `standard` | CI + happy path + primary failure paths (+ real browser check for new UI) | Standard independent review (`HIGH`-only; UI review only for major new page/redesign) |
| **C3 Large / High-Risk** | Auth/authz, secrets/PII, security/path-safety boundary, money/irreversible data, DB migration, breaking API/`main`, concurrency, core engine refactor, infra/CI/deploy/packaging | `high-risk` | CI + full core flows + high-risk/security/idempotency tests + honest `NOT_RUN` | Independent review + **Architect final gate** (+ human gate for prod/irreversible ops) |

- **Spike modifier**: unknowns dominate → timeboxed isolated worktree (`spike/{name}`, code
  never merges) → learnings feed the brief/spec → reclassify.
- **Review bar (`HIGH`-only blocking)**: Verdict is strictly `SHIP | NEEDS_WORK | BLOCKED`
  with `file:line` evidence. Block (`NEEDS_WORK` / `BLOCKED`) **ONLY on `HIGH`/severe
  findings** (main flow broken, data corruption/loss, security/auth/PII/path-safety leak,
  breaks `main`, unmet core requirement, test dishonesty). `MED`/`LOW` items are reported as
  non-blocking `ADVISORY` notes. Unattended failure: `NEEDS_WORK` → 1 fix cycle → still
  failing → `BLOCKED`.

## 2. Unattended Bot Worker Contract

Distinguish permitted feature-branch delivery from hard-blocked operations:

- **Allowed (dispatched Bot Worker mode)**: when explicitly dispatched to an isolated
  worktree on a feature branch under a harness whose declarative policy permits branch push,
  a worker may create atomic Conventional Commits (`{type}({scope}): {summary}`, optional
  `({task-id})`), push **only that feature branch** to `origin`, and open a non-draft PR.
  *(Interactive Claude Code defaults to human-only `git push` via `.claude/settings.json`.)*
- **Hard-blocked (all runners, zero exceptions)**:
  - Direct push to `main` or `master`.
  - Force-push (`-f` / `--force` / `--force-with-lease`), history rewrite on shared branches
    (`git reset --hard`, `git rebase`), or recursive force delete (`rm -rf`).
  - Unauthorized PR merge, deploy, release/packaging, or cluster mutation (`kubectl`/`oc
    delete`, prod `--context`).
  - Reading or exposing `.env*`, `*.pem`, credentials, or PII.
- **No env-var permission switches**: never grant, toggle, or bypass permissions via
  environment variables. Enforce all access controls strictly in declarative harness config
  (e.g., `.claude/settings.json`) and fail-safe hooks.

## 3. Workspace Hygiene, Parallel Worktrees & 40% Context Handoff (Pattern B)

- **Protected parent root**: NEVER create worktrees, clones, logs, or scratch files directly
  in the parent workspace directory (`../`). Put spike or temporary worktrees under a
  dedicated isolated root such as `${WORKTREE_ROOT:-/tmp/worktrees}/spike-{name}` (or the
  orchestrator's managed worktree directory).
- **Parallel worktree safety**: NEVER run `git worktree prune` or `git gc --prune` (can
  corrupt active sibling worktrees sharing repository storage). Remove only your own
  finished worktree explicitly with `git worktree remove <path>`.
- **40% context handoff & lightweight contract**: when approaching ~40% context usage,
  pausing, or switching runners, flush state to a lightweight repo-local contract/handoff
  file (≤60 lines — e.g., `.forge/state/HANDOFF.json` + `.forge/changes/{change}/brief.md`
  recording goal, scope edges, invariants, completed commits, and `next_action`). Resume in
  a fresh session by reading that file and verifying commits with `git log` (git wins on
  conflict).

## 4. Engineering Discipline & Oracles

1. **External oracles & `NOT_RUN` honesty**: test/typecheck/lint/build output beats model
   self-assessment. Never claim a command passed without running it in this session; report
   every unexecuted check explicitly as `NOT_RUN` with reason.
2. **Focused testing & anti-reward-hacking**: prioritize high-risk severe issues and main
   flows (happy path + primary failure paths); skip speculative edge-case matrices.
   RED-first is mandatory for bug fixes and high-risk invariants. Never weaken assertions,
   skip/delete tests, or hardcode literal fixtures to reach green.
3. **3-strike recovery**: 3 failed attempts (distinct hypotheses) → fresh-context respawn
   with structured debugging → 3 more → `BLOCKED` with evidence. Nothing parks silently.
4. **Specs win & direct positions**: on spec/plan conflict, fix the plan; mid-build spec
   changes are append-only. If an idea is unsound, state why and give a better alternative
   in the same reply — no hedging.
5. **Minimal modular code**: satisfy the locked spec cleanly with zero speculative
   abstractions; prefer sequential vertical PR slices for C0/C1/overlapping-file C2, and
   lock file ownership before parallelizing disjoint C2/C3 work.

## 5. Precedence

1. Declarative safety config (`.claude/settings.json`) & fail-safe hooks
2. This `AGENTS.md` (cross-harness SSOT)
3. Harness control file (e.g., `CLAUDE.md`)
4. Human decisions (`/gate`, exact-operation approvals)
5. Task-specific dispatch instructions · 6. Style preferences

Same-level conflict: narrower rule wins; still tied → ask the human / coordinator.
