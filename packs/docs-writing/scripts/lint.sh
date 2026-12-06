#!/usr/bin/env bash
# 공통 규칙 점검(제목 형태, 이력 표현). 인자는 lint.py 로 그대로 넘긴다.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 -I "$here/lint.py" "$@"
