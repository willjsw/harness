#!/usr/bin/env bash
# 읽기 전용 점검 후 보고서를 채운다. 보고서 경로를 안 주면 새로 만든다.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
report="${1:-$(bash "$here/new-report.sh")}"
python3 -I "$here/scan.py" "$report"
echo "보고서: $report"
