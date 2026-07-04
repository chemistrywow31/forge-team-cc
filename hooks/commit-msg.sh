#!/usr/bin/env bash
# commit-msg.sh — 攔 bash 的 git commit:格式 + 測試檔變更者檢查;exit 2 = block
set -euo pipefail
IN="$(cat)"; CMD="$(echo "$IN" | jq -r '.args.command // .tool_input.command // empty')"
echo "$CMD" | grep -q 'git commit' || exit 0
MSG="$(echo "$CMD" | sed -n 's/.*-m *["'\'']\([^"'\'']*\).*/\1/p')"
echo "$MSG" | grep -Eq '^(feat|fix|test|refactor|chore|docs|infra)\([a-z0-9-]+\): .+ \((T[0-9]+[a-z]?|M[0-9]+-T[0-9]+r?)\)$|^(chore|docs)\(' \
  || { echo "BLOCKED: commit message must be {type}({scope}): {summary} ({task-id}) — got: $MSG"; exit 2; }
AGENT="$(echo "$IN" | jq -r '.agent_type // .agent // empty')"
if git diff --cached --name-only | grep -Eq '(_test\.|\.test\.|/tests/|\.spec\.(js|ts|py))'; then
  case "$AGENT" in test-engineer|spec-analyst|"") exit 0 ;; *)
    [ -f ".forge/state/.test-edit-approved" ] || { echo "BLOCKED: $AGENT staged test-file changes without spec-analyst sign-off (.forge/state/.test-edit-approved)"; exit 2; } ;;
  esac
fi
