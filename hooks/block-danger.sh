#!/usr/bin/env bash
# stdin: JSON {agent?, args:{command}} 或 Claude/Codex hook payload
# exit 0 = pass · exit 2 = block(原因印到 stdout)
set -euo pipefail
IN="$(cat)"
CMD="$(echo "$IN" | jq -r '.args.command // .tool_input.command // .command // empty')"
[ -z "$CMD" ] && exit 0
# 參數正規化:壓縮空白、展開常見縮寫變體
NORM="$(echo "$CMD" | tr -s '[:space:]' ' ')"
block() { echo "BLOCKED: $1 — in: $NORM"; exit 2; }

echo "$NORM" | grep -Eq '(^|[;&|] *)rm +(-[a-zA-Z]*[rf][a-zA-Z]* +)+' && \
  echo "$NORM" | grep -Eq 'rm +.*(-[a-zA-Z]*r[a-zA-Z]*).*(-[a-zA-Z]*f)|rm +-[a-zA-Z]*(rf|fr)' && \
  block "recursive force delete"
echo "$NORM" | grep -Eq 'git +push +.*(--force|-f\b)|git +push\b' && block "git push is human-only"
echo "$NORM" | grep -Eq 'git +(reset +--hard|rebase) ' && block "history rewrite on shared branch"
echo "$NORM" | grep -Eq '\b(kubectl|oc) +delete\b' && block "cluster delete"
echo "$NORM" | grep -Eq '\b(kubectl|oc) +.*--context[= ][^ ]*(prod|production)' && block "prod context"
echo "$NORM" | grep -Eq '(cat|less|head|tail|grep|sed|awk) +[^|;]*\.env(\.|\b)' && block ".env read"
echo "$NORM" | grep -Eq 'curl +[^|]*\| *(ba)?sh' && block "curl | sh"
exit 0
