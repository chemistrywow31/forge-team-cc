#!/usr/bin/env bash
# stdin: Claude Code hook JSON {tool_input:{file_path}}(舊 {args:{filePath}} 亦容忍);回饋印 stdout
# exit 0 = pass/feedback · exit 2 = block(同檔同錯第 2 次;原因印到 stderr)
# Fail-safe:環境問題(缺 jq、壞 JSON、空 stdin、缺 formatter/linter 工具鏈)一律 exit 0;
#           只有真正的品質裁決(工具鏈在、且同檔同錯第 2 次)才 exit 2。
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
F="$(printf '%s' "$IN" | jq -r '.tool_input.file_path // .tool_input.path // .args.filePath // .args.path // empty' 2>/dev/null)" || exit 0
{ [ -n "$F" ] && [ -f "$F" ]; } || exit 0
ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || echo .)}"
REL="${F#"$ROOT"/}"                      # repo-relative (for prefix patterns like infra/**)
[ "$REL" != "$F" ] || exit 0            # cross-repo file: its own repo's oracles apply
STRIKES="$ROOT/.forge/state/.quality-strikes"
run() { "$@" 2>&1 | tail -20; return "${PIPESTATUS[0]}"; }
hash8() {
  if command -v md5sum >/dev/null 2>&1; then md5sum | cut -c1-8
  elif command -v md5 >/dev/null 2>&1; then md5 | cut -c1-8
  else cksum | tr -s ' \t' '-'
  fi
}
OUT=""; RC=0
case "$REL" in
  *.ts|*.tsx|*.js|*.jsx)
    command -v npx >/dev/null 2>&1 || exit 0
    OUT="$(run npx prettier --write "$F"; run npx eslint --fix "$F")" || RC=$? ;;
  *.go)
    command -v gofmt >/dev/null 2>&1 || exit 0
    if command -v golangci-lint >/dev/null 2>&1; then
      OUT="$(run gofmt -w "$F"; run golangci-lint run --fast "$F")" || RC=$?
    else
      OUT="$(run gofmt -w "$F")" || RC=$?
    fi ;;
  *.py)
    command -v uv >/dev/null 2>&1 || exit 0
    OUT="$(run uv run ruff check --fix "$F"; run uv run ruff format "$F")" || RC=$? ;;
  infra/*.yaml|deploy/*.yaml)
    command -v kustomize >/dev/null 2>&1 || exit 0
    OUT="$(run kustomize build "$(dirname "$F")" >/dev/null && echo OK)" || RC=$? ;;
  *) exit 0 ;;
esac
[ "$RC" -eq 0 ] && { rm -f "$STRIKES.$(printf '%s' "$F" | hash8)" 2>/dev/null || true; exit 0; }
KEY="$STRIKES.$(printf '%s' "$F$OUT" | hash8)"
if [ -f "$KEY" ]; then
  { echo "QUALITY BLOCK (2nd identical failure) on $F:"; echo "$OUT"; } >&2
  exit 2
else
  mkdir -p "$ROOT/.forge/state" 2>/dev/null || true
  touch "$KEY" 2>/dev/null || true
  echo "QUALITY FEEDBACK on $F:"; echo "$OUT"
  exit 0
fi
