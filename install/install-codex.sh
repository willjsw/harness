#!/usr/bin/env bash
# 이 저장소의 팩을 현재 사용자의 Codex에 연결한다.
# 사용법: bash install/install-codex.sh
set -euo pipefail

HARNESS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"
command -v python3 >/dev/null || { echo "python3 가 필요하다" >&2; exit 1; }

link() {
  local source="$1" target="$2"
  if [ -e "$target" ] && [ ! -L "$target" ]; then
    echo "기존 파일을 덮어쓸 수 없다: $target" >&2
    exit 1
  fi
  ln -sfn "$source" "$target"
}

mkdir -p "$HOME/.local/bin" "$HOME/.agents/skills" "$CODEX_DIR"
link "$HARNESS_DIR/bin/harness" "$HOME/.local/bin/harness"
printf '  링크   %s\n' "$HOME/.local/bin/harness"

# harness가 찾는 팩만 Codex 스킬로 연결한다. 이름은 매니페스트의 name 값이다.
packs_list="$("$HARNESS_DIR/bin/harness" list -p)"
while read -r pack _; do
  case "$pack" in _*|*:_*) continue ;; esac
  dir="$HARNESS_DIR/packs/${pack/:/\/}"
  manifest="$dir/PACK.md"
  [ -f "$manifest" ] || manifest="$dir/SKILL.md"
  name="$(sed -n 's/^name:[[:space:]]*//p' "$manifest" | head -1)"
  [ -n "$name" ] || { echo "스킬 이름이 없다: $manifest" >&2; exit 1; }
  case "$name" in _*) continue ;; esac
  if [ -f "$dir/PACK.md" ] && [ ! -e "$dir/SKILL.md" ] && [ ! -L "$dir/SKILL.md" ]; then
    ln -s PACK.md "$dir/SKILL.md"
  fi
  link "$dir" "$HOME/.agents/skills/$name"
  printf '  스킬   %s\n' "$name"
done <<< "$packs_list"

# 이미 같은 규칙이 있으면 기존 전역 지침을 유지한다.
agents="$CODEX_DIR/AGENTS.md"
touch "$agents"
if grep -qF 'harness list' "$agents" && grep -qF 'harness use' "$agents" && grep -qF 'guide/common.md' "$agents"; then
  printf '  유지   %s\n' "$agents"
else
  cat >>"$agents" <<'EOF'

## 하네스

작업을 시작하기 전에 `~/.local/bin/harness list -p` 로 팩 목록을 확인한다.
요청에 해당하는 팩이 있으면 `~/.local/bin/harness use <팩>` 으로 지침을 읽고 따른다.

## 문서 작성

모든 문서를 작성하거나 수정하기 전에 docs-writing 팩의 `guide/common.md` 를 읽는다.
문서 타입이 REPORT, SPEC, MANUAL, MEETING, NOTE, ISSUE, MR, COMMIT, MESSAGE 중 하나라면 해당 `guide/<타입 소문자>.md` 도 읽는다.
정본은 `~/.local/bin/harness use docs-writing` 출력의 `PACK_DIR` 아래에 있다.
EOF
  printf '  추가   %s\n' "$agents"
fi

# 매 사용자 요청에 팩 목록을 주입한다. 다른 hook 과 설정 값은 보존한다.
python3 - "$CODEX_DIR/hooks.json" <<'PY'
import json
import os
import pathlib
import shutil
import sys
import tempfile

path = pathlib.Path(sys.argv[1])
original = path.read_text() if path.exists() else "{}"
data = json.loads(original)
groups = data.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
command = (
    "printf '%s\\n' 'harness: 요청에 해당하는 팩은 harness use <팩>으로 읽고 따른다. 팩 지침과 관련된 작업을 사용자가 지적하면, 같은 실수가 반복되지 않도록 그 자리에서 해당 팩의 수정안을 제시한다. harness 저장소의 파일을 수정한 경우에는 ~/harness/AGENTS.md 의 유지보수 규칙을 따른다.'; "
    '"$HOME/.local/bin/harness" list -p'
)
found = False
for group in groups:
    for handler in group.get("hooks", []):
        existing = handler.get("command", "")
        if handler.get("type") == "command" and "bin/harness" in existing and "list -p" in existing:
            handler.update(command=command, timeout=10)
            found = True
if not found:
    groups.append({"hooks": [{"type": "command", "command": command, "timeout": 10}]})
updated = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
if updated != original:
    if path.exists():
        shutil.copy2(path, path.with_name("hooks.json.bak"))
    fd, temp = tempfile.mkstemp(prefix=".hooks.json.", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            out.write(updated)
        os.chmod(temp, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
print(f"  {'유지' if updated == original else '설정'}   {path} UserPromptSubmit hook")
PY

"$HARNESS_DIR/bin/harness" check
