---
name: housekeeping
description: Obsidian 볼트 10개의 미커밋 문서, 태그·백링크·프론트매터, 3개월 넘은 낡은 문서를 점검하고 Sunwoo-Jung/housekeeping 에 보고서를 남긴다.
requires: docs-writing
---

# housekeeping

## 사용 시점

"housekeeping 실행", "볼트 점검" 과 같이 사용자가 볼트 정기 점검을 지시한 경우에 사용한다.

## 구현 범위

housekeeping 팩에는 읽기 전용 점검(`scan`)이 구현되어 있다.
볼트 점검은 **사용자가 실행을 지시한 경우에만** 수행한다.
문서를 수정하는 정리(태그, 백링크, 프론트매터)는 구현되어 있지 않다.
사용자가 수정까지 지시한 경우에만 아래 3번 절차로 수행한다.

## 진행 순서

1. `harness run housekeeping scan [보고서경로]` 로 읽기 전용 점검을 수행하고 보고서를 작성한다.
   경로를 생략한 경우에는 `Sunwoo-Jung/housekeeping/<yyyymmdd>-housekeeping.md` 를 새로 생성한다.
   보고서 파일(`<yyyymmdd>-housekeeping[-n].md`)은 점검 대상에서 제외한다.
2. 대상 볼트는 `~/Documents/Obsidian/` 직하 폴더 중 `.obsidian/` 이 있고 이름이 점(`.`)으로 시작하지 않는 폴더이다.
   `config/` 와 같은 비볼트 폴더와 새 볼트의 원형인 `.TEMPLATE_VAULT` 는 제외한다.
3. 점검 (실행 지시 시)
   1. 커밋되지 않은 신규 문서: 볼트별 `git status`.
      git 이 없는 볼트(`Resources`, `Sunwoo-Jung`)는 제외하고, 제외 사실을 보고서에 기재한다.
   2. 태그, 백링크, 프론트매터 정리: 문서를 수정하므로, 해당 볼트의 `_SKILL/` 스킬이 있는 경우에는 그 규칙을 따른다.
   3. 낡은 문서: 최근 수정이 3개월을 넘은 문서, 완성도가 낮은 낙서, 사실관계가 의심되는 문서를 찾는다.
      기준일과 판정 근거를 반드시 기재한다.
4. `guide/report-format.md` 의 규칙에 따라 보고서를 작성한다.
5. 서식 규칙 적용: `harness use docs-writing` 을 읽고 `type=REPORT` 규칙(프론트매터, 문체, 표기)을 따른다.
   섹션 구성은 `scan` 이 생성한 구조와 `guide/report-format.md` 를 따르며, 변경하지 않는다.
   작성 후에는 규칙의 검수 체크리스트로 점검하고, 통과하지 못한 항목은 사용자에게 보고한다.
   보고서 파일만 수정하고, 다른 문서는 삭제하거나 수정하지 않는다.
   `docs-writing` 팩이 없는 경우에는 작업을 중단하고 사용자에게 알린다.
   이 경우에도 `scan` 이 생성한 보고서는 그대로 유효하다.

## 제한

- 볼트 문서를 삭제하지 않는다.
  삭제 대상 문서는 보고서에만 기재한다.
- 문서를 수정하기 전에 `git status` 로 내가 만들지 않은 미커밋 변경이 섞였는지 확인하고, 내 변경만 커밋한다.
- Obsidian 은 문서 조회 시각을 기록하지 않으며, 파일 접근 시각(atime)은 신뢰할 수 없다.
  따라서 낡은 문서는 수정 시각(git 로그 또는 mtime)만 기준으로 판정한다.

## 파일

- `guide/report-format.md`: 보고서 작성 규칙
- `scripts/new-report.sh`: 보고서 파일 이름 결정 (같은 날짜에는 번호 증가)
- `scripts/scan.sh`: 읽기 전용 점검 실행 (`scan.py` 호출)
- `scripts/scan.py`: 볼트 점검과 보고서 작성.
  보고서 구조의 유일한 출처

## 확인 필요 항목

| 대상 | 확인 사항 | 근거 | 추가 검토 |
| --- | --- | --- | --- |
| 제한 | 조회 시각 기준의 낡은 문서 판정 방법 | Obsidian 이 조회 시각을 기록하지 않음 | 조회 기준 결정 |
