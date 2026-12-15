# Forge Team CC — Deployment & Onboarding

Lean Claude Code edition of the Forge engineering harness, aligned with **Factory v2**.
Cross-harness process rules live in `AGENTS.md` (single source of truth); `CLAUDE.md`
imports `@AGENTS.md` and adds only Claude Code–specific dispatch, hooks, and commands.

**Model**: **C0–C3 complexity-driven** sizing (mapped to `fast` / `standard` / `high-risk`)
with one routine human gate (requirement confirmation), unattended execution, `HIGH`-only
review blocking (`SHIP | NEEDS_WORK | BLOCKED`), unattended Bot Worker safety boundaries,
and portable workspace/worktree hygiene (Pattern B).

## Deploy

1. Copy the contents of this repository into your target project root: `AGENTS.md`,
   `CLAUDE.md`, `.claude/`, and `hooks/` (`.forge/` is created at runtime on
   `standard`/`high-risk` runs).
2. Ensure hooks are executable and the repo is git-initialized:
   ```sh
   chmod +x hooks/*.sh
   ```
3. Optional push notifications (`hooks/notify.sh`):
   ```sh
   export FORGE_NTFY_TOPIC=<your-topic>   # ntfy.sh push; defaults to terminal bell
   ```
4. Quick smoke check: `/agents` lists 5 subagents; ask `"what are the Forge operating rules?"`
   to confirm `AGENTS.md` + `CLAUDE.md` load; verify `git push` is denied in interactive
   Claude Code; run one `C0`/`fast` task end-to-end.

## Daily Use

- Start or resume via `/forge <one-line goal>` (bare `/forge` resumes from `.forge/state/HANDOFF.json`).
- **C0 (`fast`)** (docs/copy/tiny CSS, ≤30 LOC, ≤2 files): zero ceremony — edit directly,
  CI green + self-check → merge.
- **C1 (`fast`/`standard`)** (scoped fix or small UI/API tweak, ≤200 LOC, ≤5 files):
  happy-path smoke (+ RED regression test for bug fix) → 1 lightweight independent review
  (`HIGH`-only).
- **C2 (`standard`)** (multi-file feature, new UI flow/API endpoint): 1-file brief/plan →
  happy path + primary failure paths → standard independent review (`HIGH`-only).
- **C3 (`high-risk`)** (auth, secrets/PII, irreversible data, migrations, core refactor,
  infra/CI/deploy, breaking API/`main`): full spec/design/plan → full core + high-risk tests
  → independent review + Architect final gate → post-run report.
- On-demand codebase map: ask `/forge map the codebase` when onboarding an unfamiliar repo
  to generate `.forge/knowledge/CODEBASE.md`.
- Controls: `/status`, `/gate <approve|revise|reject|abort|hold>`, `/amend <what>`,
  `/pause`, `/resume`. Interactive `git push` and all prod mutations are human-gated;
  dispatched Bot Workers may push only their assigned feature branch and open PRs (never
  push `main`/`master`, force-push, merge/deploy without approval, or read `.env*`).

## Customizing Defaults

- **Output style (`i-have-adhd`)**: enabled by default via `"outputStyle": "i-have-adhd"` in
  `.claude/settings.json` (defined in `.claude/output-styles/i-have-adhd.md`). Remove that
  key from `.claude/settings.json` (or point it to another style) to use Claude Code's
  default output formatting.
- **Language (`zh-TW`)**: `CLAUDE.md` defaults to the user's language (`zh-TW` expected).
  Edit the *Communication & Output Style* line in `CLAUDE.md` to change or remove the hint.
- **Agent models**: agent files omit `model:` so all subagents inherit your active session
  model. Add `model: <name>` to any `.claude/agents/*.md` frontmatter if you want per-agent
  pinning.

## Known Limitations (Honest Edition)

- `hooks/block-danger.sh` parses shell segments to block common destructive patterns (`rm -rf`
  / `--recursive --force`, `git push`, `git reset --hard`, `git rebase`, `kubectl/oc delete`,
  prod `--context`, shell `.env` reads, `curl | sh`) without false-blocking commit messages
  or `grep`. Native `permissions.deny`/`ask` rules in `.claude/settings.json` remain the
  harder enforcement layer.
- `hooks/commit-msg.sh` validates Conventional Commits format (`(T{n})` suffix optional) and
  fails open if a commit uses an external message file (`-F`) or editor.
- All hooks are fail-safe: missing runtime tools or malformed hook JSON exit `0` so tooling
  never wedges on environment issues; only policy violations exit `2`.
