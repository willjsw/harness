# harness

harness 는 작업에 필요한 가이드, 스크립트, 에셋을 팩 단위로 묶어 두고, 필요한 시점에만 불러오는 코어이다.

## 설계 원칙

1. **작업 규칙의 정본은 팩에 둔다.**
   전역 설정에는 팩 본문을 복사하지 않고 스킬 링크, 지침 포인터, hook 만 둔다.
   Claude 는 `CLAUDE.md` 의 import 와 `SessionStart` hook 으로 팩을 확인한다.
   Codex 는 `AGENTS.md` 의 지침과 `UserPromptSubmit` hook 으로 팩을 확인한다.
   Claude 의 `PostToolUse` hook 은 마크다운 저장 시 `docs-writing/scripts/hook.sh` 를 실행한다.
2. **harness 코어는 최소한으로 유지한다.**
   harness 코어는 `bin/harness` 스크립트 하나이다.
   harness 코어는 팩의 내용을 해석하지 않고 위치만 관리한다.
3. **팩은 작업 단위의 묶음이다.**
   팩 하나는 작업 하나에 필요한 가이드 마크다운, 셸 스크립트, 에셋을 한 폴더에 둔다.
4. **팩 지침은 명시적으로 로드한다.**
   에이전트에게는 팩 목록(팩 이름과 한 줄 설명)만 항상 노출한다.
   팩의 지침은 `harness use <팩>` 을 호출한 경우에만 맥락에 포함된다.

## 저장소 구조

```
harness/
├── AGENTS.md               # 저장소 유지보수 규칙 (CLAUDE.md 가 import)
├── CLAUDE.md
├── .github/
│   ├── pull_request_template.md       # 작업 브랜치 → develop
│   ├── PULL_REQUEST_TEMPLATE/release.md # develop → main
│   └── workflows/
│       ├── auto-merge-develop.yml
│       └── assign-owner.yml
├── bin/harness             # 코어 (조회, 로드, 실행)
├── install/
│   ├── install-claude.sh   # Claude Code 연결
│   └── install-codex.sh    # Codex 연결
├── README.md
└── packs/
    └── <팩 이름>/
        ├── PACK.md         # 매니페스트 + 진입 가이드 (유일한 필수 파일)
        ├── guide/*.md      # 세부 가이드 (PACK.md 가 필요할 때만 가리킴)
        ├── scripts/*.sh    # 실행 스크립트
        └── assets/         # 템플릿, 이미지, 샘플 데이터
    └── <그룹>/             # PACK.md 가 없는 폴더 = 그룹 (한 단계만)
        └── <팩 이름>/      # 이름은 <그룹>:<팩 이름>
```

## 설치

저장소를 내려받은 뒤 `install/` 의 에이전트별 설치 스크립트를 실행한다.
설치 스크립트는 여러 번 실행해도 결과가 같다.
팩을 추가하거나 저장소 위치를 옮긴 경우에도 스크립트를 다시 실행한다.
설치와 실행에 필요한 도구는 `bash`, `python3` 이며, 터미널 목록 화면에는 `fzf` 가 추가로 필요하다.

### Claude

저장소 루트에서 `bash install/install-claude.sh` 를 실행한다.
설치 스크립트는 다음 구성을 수행하며, 이미 구성된 항목은 `유지` 로 표시하고 건너뛴다.

| 순서 | 구성 | 위치 | 역할 |
| --- | --- | --- | --- |
| 1 | `harness` 명령 링크 | `~/.local/bin/harness` | 어느 폴더에서든 `harness` 를 실행 |
| 2 | 팩별 스킬 링크 | 팩 폴더의 `SKILL.md` → `PACK.md`, `~/.claude/skills/<name>` → 팩 폴더 | Claude 가 스킬 목록에서 팩을 선택 |
| 3 | 공통 규칙 import | `~/.claude/CLAUDE.md` 의 「문서 작성」 절 | 모든 세션에 문서 작성 공통 규칙을 적용 |
| 4 | `SessionStart` hook | `~/.claude/settings.json` | 세션 시작 시 `harness list` 결과, 팩 수정 제안 규칙, 유지보수 규칙 안내를 맥락에 주입 |
| 5 | `PostToolUse` hook | `~/.claude/settings.json` | 마크다운 문서 저장 시 lint 와 표현 사전 검사를 실행하고 경고를 Claude 에 전달 |

- 스킬 이름은 `PACK.md` 프론트매터의 `name` 값이다.
  이름이 `_` 로 시작하는 팩(`_example` 등)은 링크하지 않는다.
- 설치 스크립트는 기존 `settings.json` 의 다른 hook 을 유지한다.
  harness 가 등록한 hook 은 현재 정의와 다른 경우에 `갱신` 으로 표시하고 덮어쓴다.
  설치 스크립트는 `settings.json` 을 변경하기 전에 `settings.json.bak` 으로 백업한다.
- 설치 스크립트는 hook 과 CLAUDE.md 에 harness 저장소의 실제 경로를 기록한다.
  harness 저장소 위치를 옮긴 경우에는 설치 스크립트를 다시 실행하고, 이전 경로를 가리키는 hook 과 import 항목을 직접 삭제한다.

설치 결과는 다음 방법으로 확인한다.

| 확인 대상 | 방법 | 정상 결과 |
| --- | --- | --- |
| 팩 구성 | 스크립트 마지막에 실행되는 `harness check` | `OK` |
| 스킬 링크 | `find ~/.claude/skills -type l ! -exec test -e {} \; -print` | 출력 없음 |
| 팩 목록 주입 | 새 Claude 세션에서 "harness 팩 목록을 알려줘" 요청 | 세션 시작 시 주입된 목록을 인용하여 응답 |
| 문서 점검 | 한 줄에 두 문장을 작성한 마크다운 파일을 Claude 에게 저장하도록 요청 | Claude 가 「문장」 경고를 받고 문서를 수정 |

Claude 에서 harness 연결을 제거하는 경우에는 위 구성 표의 항목을 역순으로 삭제한다.
`settings.json` 에서는 명령에 `harness` 경로가 포함된 hook 항목만 삭제한다.

### Codex

저장소 루트에서 `bash install/install-codex.sh` 를 실행한다.
설치 스크립트는 harness 저장소의 실제 위치를 기준으로 다음 항목을 설정한다.

| 순서 | 구성 | 위치 | 역할 |
| --- | --- | --- | --- |
| 1 | `harness` 명령 링크 | `~/.local/bin/harness` | 어느 폴더에서든 팩을 조회하고 실행 |
| 2 | 팩별 스킬 링크 | 팩 폴더의 `SKILL.md` → `PACK.md`, `~/.agents/skills/<name>` → 팩 폴더 | Codex 가 요청에 맞는 스킬을 선택 |
| 3 | 전역 작업 지침 | `~/.codex/AGENTS.md` | 작업 시작 시 목록을 확인하고 관련 팩의 지침을 읽도록 지시 |
| 4 | `UserPromptSubmit` hook | `~/.codex/hooks.json` | 매 사용자 요청에 팩 목록, 팩 수정 제안 규칙, 유지보수 규칙 안내를 주입 |

- 스킬 이름은 `PACK.md` 프론트매터의 `name` 값이다.
  이름이 `_` 로 시작하는 예시 팩은 링크하지 않는다.
- 기존 `AGENTS.md` 에 팩 확인 규칙과 문서 작성 규칙이 있는 경우에는 설치 스크립트가 해당 내용을 유지한다.
  두 규칙이 없는 경우에는 설치 스크립트가 추가한다.
- 설치 스크립트는 기존 `hooks.json` 의 다른 hook 을 유지한다.
  설치 스크립트는 `hooks.json` 을 변경하기 전에 `hooks.json.bak` 으로 백업한다.
- `CODEX_HOME` 을 설정한 환경에서는 `AGENTS.md` 와 `hooks.json` 을 해당 디렉터리에 작성한다.
- harness hook 은 `~/.local/bin/harness` 를 직접 실행하므로, `~/.local/bin` 이 `PATH` 에 없어도 동작한다.
  터미널에서 `harness` 명령을 직접 실행하려면 `~/.local/bin` 을 `PATH` 에 추가한다.
- Codex 는 `UserPromptSubmit` hook 출력이 `[` 또는 `{` 로 시작하면 JSON 으로 해석한다.
  harness hook 은 일반 텍스트를 전달하므로 `harness:` 접두사로 시작한다.
- 설치 후에는 새 Codex 세션을 시작한다.
  Codex 가 hook 신뢰 확인을 표시하는 경우에는 등록된 명령을 확인하고 허용한다.

설치 결과는 다음 방법으로 확인한다.

| 확인 대상 | 방법 | 정상 결과 |
| --- | --- | --- |
| 팩 구성 | 스크립트 마지막에 실행되는 `harness check` | `OK` |
| 스킬 링크 | `find ~/.agents/skills -type l ! -exec test -e {} \; -print` | 출력 없음 |
| hook 설정 | `python3 -m json.tool "${CODEX_HOME:-$HOME/.codex}/hooks.json" >/dev/null` | 오류 없이 종료 |
| 팩 적용 | 새 Codex 세션에서 팩이 필요한 작업을 요청 | 팩 목록을 확인하고 해당 팩의 지침을 읽은 뒤 작업 |

Codex 는 스킬의 `name` 과 `description` 으로 관련 팩을 선택한다.
`UserPromptSubmit` hook 은 팩 목록을 전달하고, `AGENTS.md` 는 필요한 팩을 `harness use <팩>` 으로 읽도록 지시한다.

Codex 에서 harness 연결을 제거하는 경우에는 `~/.agents/skills` 의 harness 팩 링크와 `~/.local/bin/harness` 링크를 삭제한다.
`AGENTS.md` 에 추가한 하네스 지침과 `hooks.json` 의 harness `UserPromptSubmit` 항목도 삭제한다.

## 저장소 유지보수

harness 저장소 자체를 수정할 때의 브랜치, 커밋, PR, jj 사용 규칙은 `AGENTS.md` 에 둔다.
`CLAUDE.md` 는 `AGENTS.md` 를 import 하므로 Claude 와 Codex 가 같은 규칙을 읽는다.
다른 프로젝트 세션에서 harness 파일을 수정하는 경우에는 세션 시작 hook 의 안내문이 `AGENTS.md` 를 가리킨다.

| 브랜치 | 병합 방식 |
| --- | --- |
| 작업 브랜치 → `develop` | `auto-merge-develop` workflow 가 자동 승인 후 병합 |
| `develop` → `main` | 릴리스 템플릿(`release.md`)으로 PR 을 생성하고 개발자가 직접 병합 |

## 에이전트의 팩 사용 흐름

```mermaid
sequenceDiagram
    participant U as 사용자
    participant A as 에이전트
    participant H as harness 코어
    participant P as 팩 폴더
    U->>A: 작업 지시
    A->>H: harness list
    H-->>A: 팩 이름과 한 줄 설명
    A->>H: harness use 팩
    H->>P: PACK.md 와 파일 목록 읽기
    H-->>A: PACK_DIR 경로와 진입 가이드
    A->>P: 필요한 guide 문서만 추가로 읽기
    A->>H: harness run 팩 스크립트 인자
    H->>P: scripts 의 스크립트 실행, HARNESS_PACK_DIR 주입
```

## 에이전트 맥락 비용

| 단계 | 맥락에 포함되는 내용 | 시점 |
| --- | --- | --- |
| 1 | `harness list` 출력 (팩당 한 줄) | 세션 시작 시 hook 으로 주입하거나 에이전트가 팩을 선택할 때 |
| 2 | 선택한 팩의 `PACK.md` | `harness use` 호출 시 |
| 3 | `guide/*.md` 중 필요한 문서 | `PACK.md` 가 지시할 때 |

## 팩 목록 조회

`harness list` 의 출력 형태는 실행 환경에 따라 다르다.

| 실행 환경 | 동작 |
| --- | --- |
| 사람이 터미널에서 실행 (`fzf` 필요) | 왼쪽에 팩 이름을 나열하고 오른쪽 창에 `PACK.md` 를 표시한다(`glow` 가 있으면 마크다운으로 렌더링). 방향키로 이동하고, Enter 로 `harness use` 결과를 출력하며, Esc 로 취소한다 |
| 파이프, 에이전트 등 터미널이 아닌 환경 | 이름과 설명의 두 열 텍스트를 출력한다. 맥락에는 이 텍스트만 포함된다 |
| `harness list -p` | 터미널에서도 두 열 텍스트로 출력한다 |

## 팩 이름과 그룹

팩을 `packs/<그룹>/<팩>/` 에 두면 팩 이름은 `<그룹>:<팩>` 이 된다.
예: `packs/inticube/weekly-report/` → `inticube:weekly-report`

- `PACK.md` 가 있는 폴더는 팩이고, `PACK.md` 가 없는 최상위 폴더는 그룹이다.
  중첩은 한 단계까지 허용한다.
- 팩 이름은 모든 명령에서 동일하다.
  예: `harness use inticube:weekly-report`, `requires: inticube:weekly-report`, `harness run inticube:weekly-report <스크립트>`
- 그룹에 속하지 않은 팩은 접두사 없이 지칭한다.
- 그룹은 폴더이므로 회사 팩을 별도로 관리할 수 있다.
  예: `packs/inticube` 를 회사 저장소 폴더로 향하는 심볼릭 링크로 두거나 `.gitignore` 에 등록한다.
- `harness list` 는 그룹 필터를 제공하지 않는다.
  fzf 화면에서 `inticube:` 를 입력하여 필터링한다.
- `PACK.md` 프론트매터에는 `group:` 필드를 두지 않는다.
  필드 값과 폴더 구조가 불일치할 수 있기 때문이다.

## 스킬과 팩의 연결

팩은 Claude 와 Codex 의 스킬로도 동작한다.
Codex 스킬 폴더에는 `name` 과 `description` 프론트매터를 가진 `SKILL.md` 가 필요하다.
`PACK.md` 는 harness 의 매니페스트이므로 Codex 의 스킬 진입 파일로는 사용되지 않는다.
설치 스크립트가 다음 두 링크를 생성한다.

- 팩 안의 `SKILL.md` → `PACK.md` 상대 링크
  Claude 와 Codex 는 `SKILL.md` 를 읽고, `harness` 는 `PACK.md` 를 먼저 읽는다.
  `PACK.md` 프론트매터의 `name` 은 스킬 이름(예: `inticube-weekly-report`)이고, 팩 이름은 폴더 위치로 결정된다.
- 에이전트 스킬 폴더(`~/.claude/skills/<스킬 이름>`, `~/.agents/skills/<스킬 이름>`) → 팩 폴더 절대경로 링크
  에이전트가 이 링크를 통해 팩을 읽어도 `PACK.md` 안의 상대경로는 그대로 유효하다.

Obsidian 볼트 `_SKILL/` 의 스킬을 정본 위치에 둔 채 팩으로 사용하는 경우에는, 팩 위치에 스킬 폴더로 향하는 심볼릭 링크를 둔다.

```bash
ln -s <볼트 경로>/_SKILL/<스킬> <harness 경로>/packs/<그룹>/<팩>
```

- harness 는 팩 폴더에 `PACK.md` 가 없는 경우에 `SKILL.md` 를 매니페스트로 읽는다.
  `harness use` 는 `SKILL.md` 를 출력하고, `PACK_DIR` 은 링크를 해석한 실제 스킬 폴더이다.
- `requires`, `uses` 선언은 정본 `SKILL.md` 의 프론트매터에 기재한다.
- 볼트를 이동하거나 이름을 변경하면 팩 위치의 심볼릭 링크가 끊기고, 해당 팩이 `harness list` 에서 제외된다.
  `harness check` 가 `broken link` 로 표시한다.
  이 심볼릭 링크는 절대경로이므로 머신마다 다시 생성한다.
- `harness run` 은 `scripts/*.sh` 만 실행한다.
  스킬의 스크립트는 `SKILL.md` 본문에 기재된 방법으로 실행한다.

## 팩 간 참조

팩은 다른 팩을 참조할 수 있다.
팩 간 참조는 `PACK.md` 프론트매터에 한 줄로 선언하고, 여러 팩은 쉼표로 구분한다.

```yaml
requires: docs-writing   # 필수. 진행 순서 안에 `harness use <팩>` 명령으로도 기재한다
uses: other-pack           # 선택. 특정 상황에서만 읽는다
```

- **참조 방향:** 구체적인 팩이 범용 팩을 참조한다.
  팩 간 참조는 단방향이며, 참조 깊이는 2까지 허용한다.
- **규칙 우선순위:** 호출한 팩의 구성과 제한을 참조된 팩의 규칙보다 우선시한다.
- **팩의 독립 실행:** 참조되는 팩은 단독으로 실행할 수 있어야 한다.
  참조하는 팩은 `requires` 팩이 없어도 자체 출력만으로 유효한 결과를 내야 한다.
- **참조 조건:** 참조 조건은 프론트매터에 선언하지 않고 본문에 기술한다.
  프론트매터에는 연결 대상 팩만 기재한다.
- **참조 추적:** `harness use` 는 선언된 참조를 출력 상단에 `REQUIRES:`, `USES:` 줄로 표시한다.
  `harness refs <팩>` 은 참조 트리와 해당 팩을 참조하는 팩을 표시한다.
  `harness check` 는 존재하지 않는 팩, 순환 참조, 깊이 초과, 명령 누락, 선언 없는 사용을 검사한다.

## 제공하지 않는 기능

| 기능 | 제외 사유 |
| --- | --- |
| 팩 버전 관리 | harness 저장소의 커밋 하나가 모든 팩의 버전 하나이다. 팩 사이의 불일치는 `harness check` 로 확인한다 |
| 원격 저장소 동기화 | harness 저장소가 git 저장소이므로 `git pull` 로 충분하다 |
| 자동 팩 추천 | 에이전트가 `harness list` 의 한 줄 설명을 읽고 팩을 선택한다 |
