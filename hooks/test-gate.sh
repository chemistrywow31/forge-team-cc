#!/usr/bin/env bash
# test-gate.sh — Stop 時跑當前 change 的累積回歸清單 plan/verified.list;紅 = exit 2(理由印到 stderr)
# verified.list 由 implementer 在每個 task 完成的 atomic commit 中追加該 task 的 verify 指令
# (owner-approved mechanism 2026-07-04;plan XML 的 <verify> 是規劃內容,不在 Stop 時執行)
# 提速修正(owner-approved 2026-07-27):
#   1. HEAD 未移動且 worktree 乾淨(包含 untracked,排除 .forge/.worklog 記帳檔)→ 直接跳過;
#      上次全綠的 HEAD 記在 .forge/state/.last-verified-head。
#   2. 清單先去重(保留首次出現順序)— 同一條 suite 指令不重跑。
#   3. 全綠時順手清掉 .quality-strikes.* 殘留 marker(post-edit-quality 的 2-strike 狀態檔)。
# Fail-safe:環境問題(缺 jq、無 HANDOFF、壞 JSON、無法 cd 專案根、git 不可用)一律照常或放行,
#           絕不因環境問題 block;只有 verify 指令真的跑紅才 exit 2。
#           無可執行清單/環境缺失/stop_hook_active 均為 NOT VERIFIED,不能視為測試通過。
#           stop_hook_active 時直接放行,避免 Stop 迴圈;最終驗證由 conductor 在 archive 前執行。
set -u
not_verified() { printf 'NOT VERIFIED: %s\n' "$1" >&2; exit 0; }
IN="$(cat 2>/dev/null || true)"
command -v jq >/dev/null 2>&1 || not_verified "jq unavailable"
ACTIVE="$(printf '%s' "$IN" | jq -r '.stop_hook_active // false' 2>/dev/null)" || ACTIVE=false
[ "$ACTIVE" = "true" ] && not_verified "Stop recursion guard active"
ROOT="${CLAUDE_PROJECT_DIR:-.}"
HANDOFF="$ROOT/.forge/state/HANDOFF.json"
[ -f "$HANDOFF" ] || not_verified "no active HANDOFF"
CHANGE="$(jq -r '.change // empty' "$HANDOFF" 2>/dev/null)" || not_verified "invalid HANDOFF"
[ -n "$CHANGE" ] || not_verified "no active change"
LIST="$ROOT/.forge/changes/$CHANGE/plan/verified.list"
[ -s "$LIST" ] || not_verified "no active verified.list (missing or empty)"
COMMANDS="$(awk '!/^[[:space:]]*(#|$)/ && !seen[$0]++' "$LIST" 2>/dev/null)" || not_verified "cannot read verified.list"
[ -n "$COMMANDS" ] || not_verified "verified.list has no commands"
# --- skip when nothing testable changed since the last all-green run ---
HEADF="$ROOT/.forge/state/.last-verified-head"
HEAD="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null)" || HEAD=""
CLEAN=0
if [ -n "$HEAD" ]; then
  DIRTY="$(git -C "$ROOT" status --porcelain --untracked-files=all -- ':(exclude).forge' ':(exclude).worklog' 2>/dev/null)" || DIRTY=x
  [ -z "$DIRTY" ] && CLEAN=1
fi
[ "$CLEAN" = 1 ] && [ -f "$HEADF" ] && [ "$(cat "$HEADF" 2>/dev/null)" = "$HEAD" ] && exit 0
cd "$ROOT" 2>/dev/null || not_verified "cannot enter project root"   # verify 指令假設在專案根執行
OUTF="${TMPDIR:-/tmp}/forge-verify.out"
while IFS= read -r V; do
  case "$V" in ''|'#'*) continue ;; esac
  echo "VERIFY: $V" >&2
  bash -c "$V" >"$OUTF" 2>&1 || { echo "RED: $V" >&2; tail -15 "$OUTF" >&2; exit 2; }
done <<< "$COMMANDS"
# --- all green: checkpoint the verified HEAD, sweep stale strike markers ---
if [ "$CLEAN" = 1 ]; then printf '%s\n' "$HEAD" > "$HEADF" 2>/dev/null || true; fi
rm -f "$ROOT/.forge/state/.quality-strikes."* 2>/dev/null || true
exit 0
