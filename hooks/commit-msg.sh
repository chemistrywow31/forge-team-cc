#!/usr/bin/env bash
# commit-msg.sh — 攔 bash 的 git commit:格式 + 測試檔變更者檢查;exit 2 = block(原因印到 stderr)
# Fail-safe:環境問題(缺 jq、壞 JSON、空 stdin、不在 git work tree)一律 exit 0;
#           只有真正的 policy 違規才 exit 2。
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
CMD="$(printf '%s' "$IN" | jq -r '.tool_input.command // .args.command // empty' 2>/dev/null)" || exit 0
[ -n "$CMD" ] || exit 0
printf '%s' "$CMD" | grep -q 'git commit' || exit 0
MSG="$(printf '%s' "$CMD" | sed -n 's/.*-m *["'\'']\([^"'\'']*\).*/\1/p' | head -1)"
# heredoc/-F 形式（-m "$(cat <<'EOF' …)"）：sed 抓不到時取 << 標記後第一個非空行
case "$MSG" in
  ''|'$('*) MSG="$(printf '%s\n' "$CMD" | awk '/<</{f=1;next} f&&NF{print;exit}')" ;;
esac
# 仍解析不出 = 環境問題（fail-safe 原則），放行；只驗證第一行格式
[ -n "$MSG" ] || exit 0
printf '%s' "$MSG" | grep -Eq '^(feat|fix|test|refactor|chore|docs|infra)\([a-z0-9-]+\): .+ \((T[0-9]+[a-z]?|M[0-9]+-T[0-9]+r?)\)$|^(chore|docs)\(' \
  || { echo "BLOCKED: commit message must be {type}({scope}): {summary} ({task-id}) — got: $MSG" >&2; exit 2; }
AGENT="$(printf '%s' "$IN" | jq -r '.agent_type // .agent // empty' 2>/dev/null)" || AGENT=""
# 測試檔守門需要讀 staged 檔案:不在 work tree 就跳過(環境問題,不擋)
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
if git diff --cached --name-only 2>/dev/null | grep -Eq '(_test\.|\.test\.|/tests/|\.spec\.(js|ts|py))'; then
  # standard lane 由 implementer 撰寫 RED 測試、debugger 補 regression test(owner-approved 2026-07-27);
  # 測試誠實度由 forge-tdd 反作弊條款 + code-reviewer test-honesty pass 把關。
  case "$AGENT" in
    test-engineer|spec-analyst|implementer|debugger|"") exit 0 ;;
    *)
      APPROVED=""
      TOP="$(git rev-parse --show-toplevel 2>/dev/null)" || TOP=""
      [ -n "$TOP" ] && [ -f "$TOP/.forge/state/.test-edit-approved" ] && APPROVED=1
      [ -n "${CLAUDE_PROJECT_DIR:-}" ] && [ -f "${CLAUDE_PROJECT_DIR}/.forge/state/.test-edit-approved" ] && APPROVED=1
      [ -n "$APPROVED" ] || { echo "BLOCKED: $AGENT staged test-file changes without spec-analyst sign-off (.forge/state/.test-edit-approved)" >&2; exit 2; }
      ;;
  esac
fi
exit 0
