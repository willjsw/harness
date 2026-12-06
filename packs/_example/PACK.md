---
name: _example
description: 팩 형식 예시. 새 팩을 만들 때 이 구조를 복사한다.
---

# _example

## 사용 시점

팩이 해결하는 작업 한 가지를 한 문장으로 기술한다.

## 진행 순서

1. 이 파일의 지침을 따른다.
2. 세부 규칙이 필요한 경우에는 `guide/` 의 해당 문서만 읽는다.
3. 반복 작업은 `harness run _example <스크립트>` 로 실행한다.

## 파일

- `guide/`: 세부 가이드 (필요한 문서만 읽는다)
- `scripts/`: 실행 스크립트.
  에셋 경로는 `$HARNESS_PACK_DIR/assets` 로 참조한다
- `assets/`: 템플릿, 샘플
