#!/usr/bin/env bash
# 보고서 파일 이름을 정해 빈 파일로 잡고 경로를 출력한다. 같은 날 이미 있으면 번호를 올린다.
# 내용은 scan.py 가 쓴다.
set -euo pipefail
OUT="${HK_REPORT_DIR:-$HOME/Documents/Obsidian/Sunwoo-Jung/housekeeping}"
d=$(date +%Y%m%d)
mkdir -p "$OUT"
f="$OUT/$d-housekeeping.md"; n=1
while [ -e "$f" ]; do n=$((n+1)); f="$OUT/$d-housekeeping-$n.md"; done
: > "$f"
echo "$f"
