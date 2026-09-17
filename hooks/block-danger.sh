#!/usr/bin/env bash
# stdin: Claude Code hook JSON {tool_name, tool_input:{command}}(舊 {args:{command}} 亦容忍)
# exit 0 = pass · exit 2 = block(原因印到 stderr)
# Fail-safe:環境問題(缺 jq、壞 JSON、空 stdin)一律 exit 0,絕不因環境問題擋工具;
#           只有真正的 policy 違規才 exit 2。
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
CMD="$(printf '%s' "$IN" | jq -r '.tool_input.command // .args.command // .command // empty' 2>/dev/null)" || exit 0
[ -n "$CMD" ] || exit 0
# 參數正規化:壓縮空白、展開常見縮寫變體
NORM="$(printf '%s' "$CMD" | tr -s '[:space:]' ' ')"
block() { echo "BLOCKED: $1 — in: $NORM" >&2; exit 2; }

echo "$NORM" | grep -Eq '(^|[;&|] *)rm +(-[a-zA-Z]*[rf][a-zA-Z]* +)+' && \
  echo "$NORM" | grep -Eq 'rm +.*-[a-zA-Z]*r[a-zA-Z]*.*-[a-zA-Z]*f|rm +.*-[a-zA-Z]*f[a-zA-Z]*.*-[a-zA-Z]*r|rm +-[a-zA-Z]*(rf|fr)' && \
  block "recursive force delete"
echo "$NORM" | grep -Eq 'git +push +.*(--force|-f\b)|git +push\b' && block "git push is human-only"
echo "$NORM" | grep -Eq 'git +(reset +--hard|rebase) ' && block "history rewrite on shared branch"
echo "$NORM" | grep -Eq '\b(kubectl|oc) +delete\b' && block "cluster delete"
echo "$NORM" | grep -Eq '\b(kubectl|oc) +.*--context[= ][^ ]*(prod|production)' && block "prod context"
echo "$NORM" | grep -Eq '(cat|less|head|tail|grep|sed|awk) +[^|;]*\.env(\.|\b)' && block ".env read"
echo "$NORM" | grep -Eq 'curl +[^|]*\| *(ba)?sh' && block "curl | sh"
exit 0
