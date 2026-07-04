#!/usr/bin/env bash
# test-gate.sh — Stop 時跑當前 change 的累積回歸清單 plan/verified.list;紅 = exit 2
# verified.list 由 implementer 在每個 task 完成的 atomic commit 中追加該 task 的 verify 指令
# (owner-approved mechanism 2026-07-04;plan XML 的 <verify> 是規劃內容,不在 Stop 時執行)
set -euo pipefail
CHANGE="$(jq -r '.change // empty' .forge/state/HANDOFF.json 2>/dev/null)"; [ -z "$CHANGE" ] && exit 0
LIST=".forge/changes/$CHANGE/plan/verified.list"
[ -s "$LIST" ] || exit 0
while IFS= read -r V; do
  case "$V" in ''|'#'*) continue ;; esac
  echo "VERIFY: $V" >&2
  bash -c "$V" >/tmp/forge-verify.out 2>&1 || { echo "RED: $V" >&2; tail -15 /tmp/forge-verify.out >&2; exit 2; }
done < "$LIST"
