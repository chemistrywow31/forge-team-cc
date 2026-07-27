#!/usr/bin/env bash
# test-gate.sh — Stop 時跑當前 change 的累積回歸清單 plan/verified.list;紅 = exit 2(理由印到 stderr)
# verified.list 由 implementer 在每個 task 完成的 atomic commit 中追加該 task 的 verify 指令
# (owner-approved mechanism 2026-07-04;plan XML 的 <verify> 是規劃內容,不在 Stop 時執行)
# 提速修正(owner-approved 2026-07-27):
#   1. HEAD 未移動且 worktree 乾淨(排除 .forge/.worklog 記帳檔)→ 直接跳過;
#      上次全綠的 HEAD 記在 .forge/state/.last-verified-head。
#   2. 清單先去重(保留首次出現順序)— 同一條 suite 指令不重跑。
#   3. 全綠時順手清掉 .quality-strikes.* 殘留 marker(post-edit-quality 的 2-strike 狀態檔)。
# Fail-safe:環境問題(缺 jq、無 HANDOFF、壞 JSON、無法 cd 專案根、git 不可用)一律照常或放行,
#           絕不因環境問題 block;只有 verify 指令真的跑紅才 exit 2。
#           stop_hook_active 時直接放行,避免 Stop 迴圈。
set -u
IN="$(cat 2>/dev/null || true)"
command -v jq >/dev/null 2>&1 || exit 0
ACTIVE="$(printf '%s' "$IN" | jq -r '.stop_hook_active // false' 2>/dev/null)" || ACTIVE=false
[ "$ACTIVE" = "true" ] && exit 0
ROOT="${CLAUDE_PROJECT_DIR:-.}"
HANDOFF="$ROOT/.forge/state/HANDOFF.json"
[ -f "$HANDOFF" ] || exit 0
CHANGE="$(jq -r '.change // empty' "$HANDOFF" 2>/dev/null)" || exit 0
[ -n "$CHANGE" ] || exit 0
LIST="$ROOT/.forge/changes/$CHANGE/plan/verified.list"
[ -s "$LIST" ] || exit 0
# --- skip when nothing testable changed since the last all-green run ---
HEADF="$ROOT/.forge/state/.last-verified-head"
HEAD="$(git -C "$ROOT" rev-parse HEAD 2>/dev/null)" || HEAD=""
CLEAN=0
if [ -n "$HEAD" ]; then
  DIRTY="$(git -C "$ROOT" status --porcelain -uno -- ':(exclude).forge' ':(exclude).worklog' 2>/dev/null | head -1)" || DIRTY=x
  [ -z "$DIRTY" ] && CLEAN=1
fi
[ "$CLEAN" = 1 ] && [ -f "$HEADF" ] && [ "$(cat "$HEADF" 2>/dev/null)" = "$HEAD" ] && exit 0
cd "$ROOT" 2>/dev/null || exit 0   # verify 指令假設在專案根執行(e.g. `cd litmus && …`)
OUTF="${TMPDIR:-/tmp}/forge-verify.out"
while IFS= read -r V; do
  case "$V" in ''|'#'*) continue ;; esac
  echo "VERIFY: $V" >&2
  bash -c "$V" >"$OUTF" 2>&1 || { echo "RED: $V" >&2; tail -15 "$OUTF" >&2; exit 2; }
done < <(awk '!seen[$0]++' "$LIST")
# --- all green: checkpoint the verified HEAD, sweep stale strike markers ---
if [ "$CLEAN" = 1 ]; then printf '%s\n' "$HEAD" > "$HEADF" 2>/dev/null || true; fi
rm -f "$ROOT/.forge/state/.quality-strikes."* 2>/dev/null || true
exit 0
