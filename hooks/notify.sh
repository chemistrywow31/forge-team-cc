#!/usr/bin/env bash
# notify.sh — gate/BLOCKED/done 事件通知(夜跑必備);stdin: {event, detail}
# SHIPS UNBOUND(見 README.md);通知 hook 永不阻擋:任何失敗都 exit 0。
# Fail-safe:缺 jq/curl、壞 JSON、空 stdin 一律容忍。
set -u
IN="$(cat 2>/dev/null || true)"
EV="info"; MSG=""
if [ -n "$IN" ] && command -v jq >/dev/null 2>&1; then
  EV="$(printf '%s' "$IN" | jq -r '.event // "info"' 2>/dev/null)" || EV="info"
  MSG="$(printf '%s' "$IN" | jq -r '.detail // ""' 2>/dev/null)" || MSG=""
fi
if [ -n "${FORGE_NTFY_TOPIC:-}" ] && command -v curl >/dev/null 2>&1; then
  curl -sf -d "[$EV] $MSG" "https://ntfy.sh/$FORGE_NTFY_TOPIC" >/dev/null 2>&1 || true
fi
printf '\a'   # terminal bell fallback
exit 0
