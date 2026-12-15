#!/usr/bin/env bash
# commit-msg.sh — Claude Code PreToolUse(Bash) Conventional Commits check.
# Accepts standard Conventional Commits with optional scope and optional (T{n}) / (M{n}-T{n}) task suffix.
# exit 0 = allow · exit 2 = block (reason on stderr).
# Fail-safe: missing runtime, bad JSON, empty stdin, or unparseable external message (-F/editor) exits 0.
set -u
IN="$(cat 2>/dev/null || true)"
[ -n "$IN" ] || exit 0

if command -v python3 >/dev/null 2>&1; then
  IFS= read -r -d '' PY_CODE <<'PY' || true
import json, os, re, shlex, sys

try:
    data = json.loads(sys.stdin.read())
except Exception:
    sys.exit(0)

if not isinstance(data, dict):
    sys.exit(0)

cmd = (
    (data.get("tool_input") or {}).get("command")
    if isinstance(data.get("tool_input"), dict) else None
) or (
    (data.get("args") or {}).get("command")
    if isinstance(data.get("args"), dict) else None
) or data.get("command")

if not isinstance(cmd, str) or "git" not in cmd or "commit" not in cmd:
    sys.exit(0)

CONV_RE = re.compile(
    r"^(feat|fix|test|refactor|chore|docs|infra|ci|perf|build|style|revert)"
    r"(\([a-zA-Z0-9._/-]+\))?!?: .+$"
)

def first_non_empty_line(text: str) -> str:
    # Handle $(cat <<'EOF'\n...\nEOF\n) embedded in -m value
    m = re.search(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?\s*\n(.*)", text, re.DOTALL)
    if m:
        delim, rest = m.group(1), m.group(2)
        for line in rest.splitlines():
            s = line.strip()
            if s == delim:
                break
            if s:
                return s
    for line in text.splitlines():
        s = line.strip()
        if s:
            return s
    return ""

SEPS = {";", "&&", "||", "|", "&", "(", ")", "\n"}

try:
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()")
    lex.whitespace = " \t\r"
    lex.whitespace_split = False
    lex.commenters = "#"
    tokens = list(lex)
except ValueError:
    sys.exit(0)

segs, cur = [], []
for tok in tokens:
    if tok in SEPS:
        if cur:
            segs.append(cur)
            cur = []
    else:
        cur.append(tok)
if cur:
    segs.append(cur)

GIT_VAL_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix"}

for seg in segs:
    i = 0
    while i < len(seg) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", seg[i]) or seg[i] in ("sudo", "env", "command")):
        i += 1
    if i >= len(seg) or os.path.basename(seg[i]) != "git":
        continue
    j = i + 1
    while j < len(seg) and seg[j].startswith("-"):
        j += 2 if seg[j] in GIT_VAL_FLAGS else 1
    if j >= len(seg) or seg[j] != "commit":
        continue
    cargs = seg[j + 1 :]
    msg = None
    k = 0
    while k < len(cargs):
        a = cargs[k]
        if a in ("-m", "--message") and k + 1 < len(cargs):
            msg = cargs[k + 1]
            break
        if a.startswith("--message="):
            msg = a.split("=", 1)[1]
            break
        # Combined short flags ending in m (e.g. -am "msg" or -m"msg")
        if re.match(r"^-[a-ln-zA-Z]*m$", a) and k + 1 < len(cargs):
            msg = cargs[k + 1]
            break
        if a.startswith("-m") and len(a) > 2:
            msg = a[2:]
            break
        k += 1
    if not msg:
        continue
    subject = first_non_empty_line(msg)
    if not subject:
        continue
    if not CONV_RE.match(subject):
        sys.stderr.write(
            f"BLOCKED: commit message must follow Conventional Commits "
            f"`{{type}}({{scope}}): {{summary}}` (task-id optional) — got: {subject}\n"
        )
        sys.exit(2)

sys.exit(0)
PY
  printf '%s' "$IN" | python3 -c "$PY_CODE"
  exit $?
fi

# Minimal fail-safe fallback when python3 is unavailable
command -v jq >/dev/null 2>&1 || exit 0
CMD="$(printf '%s' "$IN" | jq -r '.tool_input.command // .args.command // empty' 2>/dev/null)" || exit 0
[ -n "$CMD" ] || exit 0
printf '%s' "$CMD" | grep -q 'git commit' || exit 0
MSG="$(printf '%s' "$CMD" | sed -n 's/.*-m *"\([^"]*\)".*/\1/p' | head -1)"
[ -n "$MSG" ] || MSG="$(printf '%s' "$CMD" | sed -n "s/.*-m *'\([^']*\)'.*/\1/p" | head -1)"
[ -n "$MSG" ] || exit 0
printf '%s' "$MSG" | grep -Eq '^(feat|fix|test|refactor|chore|docs|infra|ci|perf|build|style|revert)(\([a-zA-Z0-9._/-]+\))?!?: .+$' \
  || { echo "BLOCKED: commit message must follow Conventional Commits — got: $MSG" >&2; exit 2; }
exit 0
