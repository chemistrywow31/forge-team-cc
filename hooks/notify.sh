#!/usr/bin/env bash
# notify.sh — 已綁定 Claude Code Notification;stdin: {notification_type, message}
# 舊 {event, detail} explicit callers 亦支援;未設定 Forge BLOCKED/done 自動觸發。
# 通知 hook 永不阻擋:任何失敗都 exit 0。
# Fail-safe:缺 jq/curl、壞 JSON、空 stdin 一律容忍。
set -u
IN="$(cat 2>/dev/null || true)"
EV="info"; MSG=""
if [ -n "$IN" ] && command -v jq >/dev/null 2>&1; then
  EV="$(printf '%s' "$IN" | jq -r '.notification_type // .event // "info"' 2>/dev/null)" || EV="info"
  MSG="$(printf '%s' "$IN" | jq -r '.message // .detail // ""' 2>/dev/null)" || MSG=""
fi
if [ -n "${FORGE_NTFY_TOPIC:-}" ] && command -v curl >/dev/null 2>&1; then
  curl -sf -d "[$EV] $MSG" "https://ntfy.sh/$FORGE_NTFY_TOPIC" >/dev/null 2>&1 || true
fi
printf '\a'   # terminal bell fallback
exit 0
