#!/usr/bin/env bash
# 시안 HTML 에 컬러 팔레트와 폰트 비교 툴바 주입. 사용: toolbar.sh <시안.html...> [--pick 역할.en=A,B,..] [--pick 역할.ko=..] [--all] [--refresh]
exec python3 "$(dirname "$0")/toolbar.py" "$@"
