#!/usr/bin/env bash
# 금지 패턴 + 토큰 파일 밖 하드코딩 색 검사. 사용: slop-scan.sh [디렉터리]. 검출 시 종료 코드 1.
set -uo pipefail
root="${1:-.}"
inc=(--include='*.css' --include='*.scss' --include='*.html' --include='*.js' --include='*.jsx'
     --include='*.ts' --include='*.tsx' --include='*.vue' --include='*.svelte')
exc=(--exclude-dir=node_modules --exclude-dir=.git --exclude-dir=dist --exclude-dir=build
     --exclude-dir=.next --exclude-dir=design --exclude='*token*')  # design/: 탐색 시안
hits=0

scan() {  # scan <라벨> <정규식>
  local out
  out=$(grep -rnE "${inc[@]}" "${exc[@]}" -e "$2" "$root" 2>/dev/null) || return 0
  while IFS= read -r l; do echo "${l%%:*}:$(cut -d: -f2 <<<"$l"): $1"; done <<<"$out"
  hits=1
}

for f in "${HARNESS_PACK_DIR:-$(dirname "$0")/..}/assets/slop-patterns.tsv" "$root/design-bans.tsv"; do
  [ -f "$f" ] || continue
  while IFS=$'\t' read -r label re; do
    [ -n "$label" ] && [ "${label:0:1}" != "#" ] && scan "$label" "$re"
  done < "$f"
done
# ponytail: 정규식 근사. 주석, 문자열의 '#abc' 앵커도 잡을 수 있음. 오검출이 많으면 AST 기반 stylelint 로 교체
scan '하드코딩 색 값' '#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?([^0-9a-zA-Z]|$)|(rgb|hsl)a?\( *[0-9]'

[ "$hits" = 0 ] && echo "OK" || exit 1
