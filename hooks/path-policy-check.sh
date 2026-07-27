#!/usr/bin/env bash
# path-policy-check.sh — Claude Code PreToolUse(Edit|Write) wrapper around hooks/path-policy.json.
# stdin: Claude hook JSON. Extracts .tool_input.file_path + the acting agent name, checks the
#   file against that agent's path-policy globs, and exits 2 (reason on stderr) on a violation,
#   else 0. Glob semantics mirror the opencode plugin (minimatch): globs apply in order, a later
#   match overrides an earlier one, and a leading "!" excludes. Matching uses bash [[ == ]]
#   pattern matching (no npm/minimatch dependency); "**" collapses to "*" (matches path separators).
# Agent detection: Claude Code supplies .agent_type for subagent (Task) calls and omits it for
#   main-session calls, so absence maps to "conductor"; unknown agent names still hit "default" (deny).
# Deps: bash + jq only.
# Fail-safe: environment problems (no jq, bad/missing JSON, empty stdin) NEVER block — exit 0.
#   Only a real policy verdict (globs parsed, file not allowed) exits 2.
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
F="$(printf '%s' "$IN" | jq -r '.tool_input.file_path // .tool_input.path // .args.filePath // .args.path // empty' 2>/dev/null)" || exit 0
[ -n "$F" ] || exit 0
AGENT="$(printf '%s' "$IN" | jq -r '.agent_type // .agent // .subagent // empty' 2>/dev/null)" || AGENT=""
[ -n "$AGENT" ] || AGENT="conductor"   # no agent field = main session = conductor (Task subagents carry agent_type)
POLICY="${CLAUDE_PROJECT_DIR:-.}/hooks/path-policy.json"
[ -f "$POLICY" ] || exit 0
ROOT="${CLAUDE_PROJECT_DIR:-.}/"
REL="${F#"$ROOT"}"                       # strip repo-root prefix -> repo-relative path
[ "$REL" != "$F" ] || exit 0             # out-of-repo file (harness memory, sibling repo): its own
                                         # repo's policy applies — mirrors post-edit-quality.sh
# Extract this agent's glob list ONCE; a jq/parse failure is environmental -> exit 0, never block.
GLOBS="$(jq -r --arg a "$AGENT" '(.[$a] // .default // [])[]' "$POLICY" 2>/dev/null)" || exit 0
allowed=0
while IFS= read -r g; do
  [ -z "$g" ] && continue
  if [ "${g:0:1}" = "!" ]; then
    [[ "$REL" == ${g:1} ]] && allowed=0
  else
    [[ "$REL" == $g ]] && allowed=1
  fi
done <<< "$GLOBS"
[ "$allowed" -eq 1 ] && exit 0
echo "BLOCKED: $AGENT may not modify $REL (path-policy)" >&2
exit 2
