#!/usr/bin/env bash
# 표현 사전 관리와 검사. 인자는 dict.py 로 그대로 넘긴다 (scan <파일…> | add | list).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 -I "$here/dict.py" "$@"
