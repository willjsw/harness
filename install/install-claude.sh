#!/usr/bin/env bash
# harness 를 이 머신의 Claude Code 에 연결한다.
# 여러 번 실행해도 결과가 같다(이미 구성된 항목은 건너뛴다).
# 사용법: bash install/install-claude.sh
set -euo pipefail

HARNESS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKS="$HARNESS_DIR/packs"
command -v python3 >/dev/null || { echo "python3 가 필요하다" >&2; exit 1; }

# 홈 디렉터리 아래 경로는 ~ 로 표기한다(CLAUDE.md import 용).
tilde() { case "$1" in "$HOME"/*) echo "~${1#"$HOME"}" ;; *) echo "$1" ;; esac; }
COMMON="$(tilde "$PACKS/docs-writing/guide/common.md")"
GUIDE_DIR="$(tilde "$PACKS/docs-writing/guide")"

log() { printf '  %-8s %s\n' "$1" "$2"; }

link_cli() {
  mkdir -p "$HOME/.local/bin"
  ln -sfn "$HARNESS_DIR/bin/harness" "$HOME/.local/bin/harness"
  log 링크 "~/.local/bin/harness"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) log 경고 "~/.local/bin 이 PATH 에 없다" ;; esac
}

# 모든 팩을 Claude 스킬로 링크한다. 스킬 이름은 PACK.md 프론트매터의 name 이다.
link_skills() {
  mkdir -p "$HOME/.claude/skills"
  find "$PACKS" -mindepth 2 -maxdepth 3 -name PACK.md | sort | while read -r manifest; do
    dir="$(dirname "$manifest")"
    case "$(basename "$dir")" in _*) continue ;; esac
    name="$(sed -n 's/^name:[[:space:]]*//p' "$manifest" | head -1)"
    [ -n "$name" ] || { log 건너뜀 "$dir (name 없음)"; continue; }
    [ -e "$dir/SKILL.md" ] || ln -s PACK.md "$dir/SKILL.md"
    ln -sfn "$dir" "$HOME/.claude/skills/$name"
    log 스킬 "$name"
  done
}

# 공통 규칙을 CLAUDE.md 에 import 한다.
claude_md() {
  local f="$HOME/.claude/CLAUDE.md"
  touch "$f"
  if grep -qF "@$COMMON" "$f"; then log 유지 "CLAUDE.md 공통 규칙 import"; return; fi
  cat >>"$f" <<EOF

## 문서 작성

모든 문서의 작성과 수정에 아래 공통 규칙을 적용한다. 정본은 harness 의 docs-writing 팩이다.
문서 타입(REPORT, SPEC, MANUAL, MEETING, NOTE, ISSUE, MR, COMMIT, MESSAGE)별 세부 규칙은
\`$GUIDE_DIR/<타입>.md\` 를 작성 전에 읽는다.

@$COMMON
EOF
  log 추가 "CLAUDE.md 공통 규칙 import"
}

# SessionStart(팩 목록 주입), PostToolUse(문서 점검) hook 을 등록한다. 기존 hook 은 유지한다.
claude_hooks() {
  local f="$HOME/.claude/settings.json"
  [ -s "$f" ] || echo '{}' >"$f"
  cp "$f" "$f.bak"
  python3 - "$f" "$HARNESS_DIR" <<'PY'
import json, sys
path, root = sys.argv[1], sys.argv[2]
d = json.load(open(path)); hooks = d.setdefault("hooks", {})
want = {
    "SessionStart": {"matcher": "^(startup|resume|clear|compact)$", "hooks": [{"type": "command", "timeout": 10,
        "command": f"echo '[harness] 작업 규칙 팩 목록. 요청에 해당하는 팩이 있으면 harness use <팩> 으로 지침을 읽고 따른다. 팩 지침과 관련된 작업을 사용자가 지적하면, 같은 실수가 반복되지 않도록 그 자리에서 해당 팩의 수정안을 제시한다. harness 저장소의 파일을 수정한 경우에는 ~/harness/AGENTS.md 의 유지보수 규칙을 따른다.'; '{root}/bin/harness' list"}]},
    "PostToolUse": {"matcher": "Write|Edit", "hooks": [{"type": "command", "timeout": 30,
        "command": f"bash '{root}/packs/docs-writing/scripts/hook.sh'"}]},
}
mark = {"SessionStart": "bin/harness", "PostToolUse": "docs-writing/scripts/hook.sh"}
for event, entry in want.items():
    cur = hooks.setdefault(event, [])
    new = entry["hooks"][0]
    found = [h for e in cur for h in e.get("hooks", []) if mark[event] in h.get("command", "")]
    if not found:
        cur.append(entry); print(f"  추가   settings.json {event} hook"); continue
    state = "유지" if all(h == new for h in found) else "갱신"
    for h in found:
        h.clear(); h.update(new)  # 기존 항목을 현재 정의로 맞춘다
    print(f"  {state}   settings.json {event} hook")
json.dump(d, open(path, "w"), ensure_ascii=False, indent=2); open(path, "a").write("\n")
PY
}

link_cli
link_skills
claude_md
claude_hooks
"$HARNESS_DIR/bin/harness" check
