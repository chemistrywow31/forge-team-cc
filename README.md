# Forge Team CC — Deployment & Onboarding

Lean Claude Code edition of the Forge engineering harness. All process rules live in
`CLAUDE.md` (single authority); this file covers deployment, customization, and daily use.

**Model**: risk-based 3-tier sizing (`fast` / `standard` / `high-risk`) with one routine
human gate (requirement confirmation), unattended execution, high-signal verification
(high-risk severe issues + main flows first), and a concise post-run report.

## Deploy

1. Copy the contents of this repository into your target project root: `CLAUDE.md`,
   `.claude/`, and `hooks/` (`.forge/` is created at runtime on `standard`/`high-risk` runs).
2. Ensure hooks are executable and the repo is git-initialized:
   ```sh
   chmod +x hooks/*.sh
   ```
3. Optional push notifications (`hooks/notify.sh`):
   ```sh
   export FORGE_NTFY_TOPIC=<your-topic>   # ntfy.sh push; defaults to terminal bell
   ```
4. Quick smoke check: `/agents` lists 5 subagents; ask `"what are the Forge operating rules?"`
   to confirm `CLAUDE.md` loads; verify `git push` is denied; run one `fast` task end-to-end.

## Daily Use

- Start or resume via `/forge <one-line goal>` (bare `/forge` resumes from `.forge/state/HANDOFF.json`).
- **`fast`** (bounded, ≤1h, no triggers): zero ceremony — conductor edits directly, runs
  targeted main-flow tests, commits with standard Conventional Commits (no task ID required).
- **`standard`** (normal features): answer batched intake questions once → concise 1-file
  brief/plan → implement + focused tests → risk-triggered review only → post-run report.
- **`high-risk`** (auth, secrets/PII, irreversible data, migrations, infra/CI, prod, breaking
  API/`main`, multi-day milestones): full spec/design/plan → focused tests → `code-reviewer`
  always runs → post-run report.
- On-demand codebase map: ask `/forge map the codebase` when onboarding an unfamiliar repo
  to generate `.forge/knowledge/CODEBASE.md`.
- Controls: `/status`, `/gate <approve|revise|reject|abort|hold>`, `/amend <what>`,
  `/pause`, `/resume`. `git push` and production mutations are always human-gated.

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
