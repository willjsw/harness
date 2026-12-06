#!/usr/bin/env bash
# Claude Code PostToolUse hook. Write/Edit 로 마크다운 문서를 쓴 직후 lint 를 실행하고,
# 경고가 있으면 stderr 로 출력하고 exit 2 로 Claude 에게 전달한다.
# 에이전트 지침 문서(~/.claude, harness, 볼트 _SKILL)는 공식 문서가 아니므로 점검하지 않는다.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
f=$(python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)
case "$f" in
  *.md) ;;
  *) exit 0 ;;
esac
case "$f" in
  "$HOME"/.claude/*|"$HOME"/.codex/*|"$HOME"/harness/*|*/_SKILL/*|*/node_modules/*|*/CLAUDE.md|*/AGENTS.md) exit 0 ;;
esac
[ -f "$f" ] || exit 0
lint=$(python3 -I "$here/lint.py" "$f"); l=$?
dict=$(python3 -I "$here/dict.py" scan "$f"); d=$?
[ $l -eq 0 ] && [ $d -eq 0 ] && exit 0
{
  echo "docs-writing 공통 규칙 점검 경고 (맥락상 타당하면 무시 가능):"
  [ $l -ne 0 ] && echo "$lint"
  [ $d -ne 0 ] && { echo "[표현 사전]"; echo "$dict"; }
} >&2
exit 2
