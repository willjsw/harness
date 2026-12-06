---
name: docs-writing
description: 문서 작성 규칙(공통 규칙, 타입별 형식과 문체, 검수 체크리스트)만 제공한다. 모든 문서에 공통 규칙을 적용하고, 타입(REPORT, SPEC, MANUAL, MEETING, NOTE, ISSUE, MR, COMMIT, MESSAGE)이 주어진 경우에는 타입 규칙을 추가로 적용한다. 템플릿, 섹션 구성, 작성은 호출한 쪽이 담당한다.
---

# docs-writing

## 사용 시점

문서를 작성하거나 수정하기 전에 규칙을 확인하는 경우에 사용한다.
다른 팩이 `harness use docs-writing` 으로 호출하며, 사용자가 "MR 규칙 알려줘" 와 같이 직접 요청할 수도 있다.
공통 규칙(`guide/common.md`)은 Claude 전역 지침(CLAUDE.md)이 import 하므로 모든 세션에 항상 적용된다.

## 담당하지 않는 범위

- docs-writing 팩은 문서를 작성하거나 수정하지 않는다.
  문서 작성은 이 팩을 호출한 쪽이 담당한다.
- docs-writing 팩은 문서 템플릿과 섹션 구성을 지정하지 않는다.
  문서 템플릿과 섹션 구성은 내용 팩(예: `housekeeping`)이 담당한다.
- docs-writing 팩은 자신을 호출한 팩을 식별하지 않는다.

## 규칙 구성

| 범위 | 규칙 | 적용 대상 |
| --- | --- | --- |
| 공통 | `guide/common.md` | 모든 문서. 타입이 없는 경우에도 적용 |
| `REPORT` | `guide/report.md` | 분석서, 검증 결과, 작업 결과 보고 |
| `SPEC` | `guide/spec.md` | 설계서, 아키텍처 문서, 인터페이스 명세서, ADR, PRD |
| `MANUAL` | `guide/manual.md` | 가이드, 매뉴얼, 절차서, README |
| `MEETING` | `guide/meeting.md` | 회의록 |
| `NOTE` | `guide/note.md` | 학습 노트, 기술 정리 문서 |
| `ISSUE` | `guide/issue.md` | 이슈, Requirement |
| `MR` | `guide/mr.md` | MR 및 PR 본문, 리뷰 답글 |
| `COMMIT` | `guide/commit.md` | 커밋 메시지 |
| `MESSAGE` | `guide/message.md` | 메일, 요청문, 전달문, 검토 회신 |

## 입력

입력은 문서 타입을 나타내는 `type` 값 하나이며, 생략할 수 있다.
`type` 을 생략하거나 위 표에 없는 타입인 경우에는 공통 규칙만 적용하고, 유사한 타입이 있으면 사용자에게 보고한다.

## 진행 순서

1. `guide/common.md` 를 읽는다.
   타입과 무관하게 항상 읽는다.
2. `type` 이 주어진 경우에는 해당 타입의 규칙 파일(`guide/<타입>.md`)을 읽는다.
3. 호출한 쪽은 공통 규칙과 타입 규칙에 따라 문서를 작성하고, 두 규칙의 검수 체크리스트로 점검한다.
4. 파일로 작성한 마크다운 문서는 `harness run docs-writing lint [--type <타입>] <파일…>` 로 점검한다.
   `--type` 을 생략한 경우에는 lint 가 문서 프론트매터의 `type` 값을 사용한다.
5. 문서 작성을 마친 후에는 `harness run docs-writing dict scan <파일…>` 로 표현 사전의 금지 표현을 검사한다.
   대화창에 출력하는 문안은 임시 파일에 저장하여 검사한다.
6. lint, 표현 사전 검사, 검수 체크리스트를 통과하지 못한 항목은 수정하거나 사용자에게 보고한다.

## 표현 사전

- 사용자가 대체 표현을 명시적으로 제시한 경우에는 즉시 `harness run docs-writing dict add` 로 등재한다.
  상세 기준은 공통 규칙의 "9. 표현 사전"을 따른다.
- 사전 항목 형식: `added`(등재 일시, `YYYY-MM-DD HH:MM:SS`), `target`(검사 대상 표현), `replace`(대체 표현 목록), `note`(설명), `regex`(정규식 여부)
- 사전 파일(`assets/dictionary.json`)은 `dict.sh` 스크립트로만 수정한다.
  사전 파일을 직접 편집한 경우에는 `dict list` 로 JSON 형식 오류가 없는지 확인한다.

## 규칙 우선순위

사용자의 명시적 지시 > 호출한 팩의 섹션 구성과 제한 > 타입 규칙 > 공통 규칙.
예를 들어 사용자가 변경 이력을 요구한 경우에는 공통 규칙의 시제 규칙보다 사용자의 요구를 우선시한다.
규칙을 따르면 호출한 팩의 제한을 위반하게 되는 경우에는 제한을 따르고 그 사실을 보고한다.
볼트 전용 스킬(예: `linux-command-vault`)의 문체 규칙은 해당 볼트 안에서 타입 규칙과 같은 순위를 가진다.

## 파일

- `guide/common.md`: 공통 규칙(적용 범위, 용어, 표현, 시제, 제목, 근거, 문서 코드, 로컬 참조, 문서 말미 구성, 표현 사전)
- `guide/<타입>.md`: 타입별 규칙 (초안)
- `scripts/lint.sh`: 공통 규칙 중 기계적으로 확인할 수 있는 항목의 점검 (`lint.py` 호출).
  점검 결과는 경고이다
- `scripts/dict.sh`: 표현 사전 관리와 검사 (`dict.py` 호출).
  하위 명령은 `scan`, `add`, `list` 이다
- `assets/dictionary.json`: 표현 사전
- `scripts/hook.sh`: Claude Code PostToolUse hook 진입점.
  마크다운 문서를 쓴 직후 lint 와 표현 사전 검사를 실행하고 경고를 에이전트에게 전달한다.
  에이전트 지침 문서(`.claude`, harness, `_SKILL`)는 점검하지 않는다
