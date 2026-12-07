# harness 유지보수 규칙

이 문서는 harness 저장소 자체를 수정하는 에이전트와 개발자가 따르는 규칙이다.
다른 프로젝트 세션에서 harness 저장소의 파일을 수정한 경우에도 이 규칙을 적용한다.
팩의 작업 규칙은 각 팩의 `PACK.md` 에 두고, 이 문서에는 저장소 운영 규칙만 둔다.

## 브랜치 구조

| 브랜치 | 역할 | 병합 주체 |
| --- | --- | --- |
| `main` | 배포 기준 브랜치 | 개발자가 `develop` 을 직접 병합한다 |
| `develop` | 통합 브랜치 | 에이전트가 PR 로 자유롭게 병합한다 |
| 작업 브랜치 | 변경 하나를 담는 브랜치 | `develop` 을 대상으로 PR 을 생성한다 |

- 에이전트는 `main` 에 push 하지 않고, `main` 을 대상으로 PR 을 생성하지 않는다.
- 작업 브랜치는 항상 최신 `develop@origin` 에서 시작한다.
- `develop` 을 대상으로 하는 PR 은 GitHub Actions 의 `auto-merge-develop` workflow 가 자동으로 승인하고 병합한다.
  자동 병합은 저장소 내부 브랜치에서 생성한 PR 이면서 Draft 가 아닌 PR 에만 적용한다.
  외부 fork 에서 생성한 PR 은 자동 병합하지 않는다.

## 작업 브랜치 이름

작업 브랜치(jj bookmark) 이름은 다음 형식을 따른다.

```
<type>/<팩 이름>/<수정 내용>
<type>/<수정 내용>        # harness 자체(코어, 설치 스크립트, 저장소 설정)에 대한 변경
```

- `type` 은 `feat`, `fix`, `docs`, `chore`, `refactor` 중 하나이다.
- 팩 이름은 `harness list` 에 표시되는 이름을 사용한다.
  그룹 팩은 `:` 대신 `-` 를 사용한다(예: `inticube-weekly-report`).
- 수정 내용은 영어 소문자와 `-` 로 짧게 기술한다.

| 변경 | 브랜치 이름 |
| --- | --- |
| docs-writing 표현 사전에 용어 등재 | `docs/docs-writing/downstream-upstream` |
| design-ui 시안 비교 툴바 추가 | `feat/design-ui/compare-toolbar` |
| 설치 스크립트의 hook 안내문 수정 | `chore/session-hook-message` |

## 커밋 메시지

커밋 메시지는 다음 형식을 따른다.

```
<type>: <요약>

- <상세 내용 1>
- <상세 내용 2>

Co-Authored-By: <에이전트 이름과 모델> <주소>
```

- `type` 은 브랜치 이름의 `type` 과 같은 값을 사용한다.
- 요약과 상세 내용은 한국어로 기술한다.
- 상세 내용은 변경한 파일이나 규칙 단위로 한 줄씩 기술한다.
- 에이전트가 작성하거나 수정한 커밋에는 `Co-Authored-By` 트레일러를 반드시 기재한다.
  어떤 에이전트가 변경했는지 이력에서 구분하기 위함이다.
  예: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- 사용자 전역 규칙의 `Co-Authored-By` 금지 규칙은 harness 저장소에 적용하지 않는다.

## 커밋 단위

- 팩 하나의 변경을 커밋 하나로 묶는다.
- 표현 사전 등재는 그 근거가 된 가이드 수정과 같은 커밋에 포함한다.
- harness 자체의 변경과 팩의 변경은 서로 다른 커밋과 브랜치로 분리한다.
- `packs/inticube/` 처럼 사내 정보가 포함된 팩은 커밋하지 않는다.
  해당 팩은 `.gitignore` 로 추적에서 제외되어 있으며, 공개 저장소에 올리지 않는다.

## jj 사용 규칙

harness 저장소는 jj 와 git 을 함께 사용하는 colocated 저장소이다.
커밋, 브랜치, push 는 jj 명령으로 수행한다.

### 작업 사본과 설치된 팩

- 설치 스크립트가 만든 스킬 링크와 hook 은 harness 작업 사본의 파일을 직접 가리킨다.
  `@` 가 어느 커밋 위에 있는지가 곧 모든 세션이 읽는 팩과 hook 의 버전이다.
- `jj new`, `jj edit`, `jj rebase` 로 `@` 의 부모를 바꾸면 다른 세션이 사용하는 팩 내용도 즉시 바뀐다.
- `jj rebase -r <커밋>` 은 그 커밋의 자손(`@` 포함)을 원래 부모 위로 옮긴다.
  `@` 가 자손인 경우에는 작업 사본에서 해당 커밋의 변경이 사라진다.
- 작업을 마친 후에는 `@` 를 개발자의 로컬 `main` 과 `develop@origin` 을 모두 포함하는 상태로 되돌린다.

  ```bash
  jj git fetch
  jj new main develop@origin   # 두 브랜치를 부모로 갖는 빈 change
  ```

### 작업 사본 snapshot

- jj 는 명령을 실행할 때마다 작업 사본의 모든 변경을 현재 change(`@`)에 자동으로 포함한다.
  다른 세션이나 사용자가 수정한 파일도 함께 포함된다.
- 커밋 전에 `jj status` 와 `jj diff --stat` 으로 `@` 에 포함된 파일을 확인한다.
- 내가 만들지 않은 변경이 섞인 경우에는 `jj split <내 파일…>` 로 내 변경만 분리한다.
  `git add` 로 선택하는 방식은 jj 에서 동작하지 않는다.

### 커밋과 메시지

- 커밋 메시지는 항상 `-m` 으로 전달한다.
  `ui.editor` 가 nvim 으로 설정되어 있어, 메시지 없이 실행하면 에이전트 세션이 편집기에서 멈춘다.
- 여러 줄 메시지는 heredoc 으로 전달한다.

  ```bash
  jj commit -m "$(cat <<'EOF'
  docs: 표현 사전에 다운스트림/업스트림 등재

  - common.md 용어 절에 음차 표기 규칙 추가
  - dictionary.json 에 하류, 상류 항목 등재

  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  EOF
  )"
  ```

- `jj split`, `jj squash`, `jj describe` 도 편집기를 열 수 있으므로 `-m` 을 함께 지정한다.

### bookmark 와 push

- jj bookmark 는 git 브랜치와 달리 새 커밋을 따라 자동으로 이동하지 않는다.
  커밋 후에는 `jj bookmark set <이름> -r @-` 로 bookmark 를 옮긴다.
- 새 작업 브랜치는 `jj git push --named <이름>=@-` 로 생성과 push 를 함께 수행한다.
- 기존 작업 브랜치는 `jj git push -b <이름>` 으로 push 한다.
- `jj git push` 를 인자 없이 실행하지 않는다.
  추적 중인 bookmark 가 모두 push 되어 `main` 까지 함께 올라갈 수 있다.
- push 한 커밋은 다시 작성하지 않는다.
  수정이 필요한 경우에는 새 커밋을 추가한다.

### 충돌

- jj 는 충돌이 있어도 명령을 중단하지 않고 충돌 상태를 커밋에 기록한다.
- push 전에 `jj log -r 'conflicts()'` 로 충돌 커밋이 없는지 확인한다.
- 충돌이 있는 경우에는 `jj resolve` 나 파일 수정으로 해소한 뒤 push 한다.

### 병합 후 동기화

- PR 이 병합된 후에는 `jj git fetch` 로 원격 상태를 가져온다.
- 다음 작업은 `jj new develop@origin` 으로 시작한다.
- 병합된 작업 bookmark 는 `jj bookmark delete <이름>` 으로 정리한다.

## PR 작성

- PR 은 `gh pr create --base develop --head <브랜치> --assignee @me` 로 생성한다.
- PR 의 Assignee 는 대상 브랜치와 관계없이 항상 저장소 소유자 계정으로 지정한다.
  `@me` 는 `gh` 에 로그인한 저장소 소유자 계정을 가리킨다.
  `assign-owner` workflow 가 PR 생성 시 저장소 소유자를 Assignee 로 다시 지정하므로, 누락된 경우에도 보정된다.
- PR 은 Draft 로 생성하지 않는다.
  Draft PR 은 자동 병합 대상에서 제외된다.
- PR 본문은 `.github/pull_request_template.md` 의 형식을 따른다.
- PR 제목은 첫 커밋의 요약 줄과 같게 기재한다.

### 릴리스 PR

- `develop` 을 `main` 으로 병합하는 PR 은 릴리스 템플릿으로 생성한다.

  ```bash
  # 템플릿을 복사하여 내용을 채운 뒤 본문 파일로 전달한다
  gh pr create --base main --head develop --title "release: <YYYY-MM-DD> develop 반영" --assignee @me --body-file <작성한 본문 파일>
  ```

- `gh pr create --template` 은 대화형 실행에서만 동작하므로 에이전트는 `--body-file` 을 사용한다.
- 개발자가 웹에서 생성하는 경우에는 비교 화면 주소에 `?template=release.md` 를 붙여 템플릿을 불러온다.
  예: `https://github.com/willjsw/harness/compare/main...develop?template=release.md`

- 릴리스 PR 은 자동 병합 대상이 아니며, 개발자가 검토 후 직접 병합한다.
- 에이전트는 개발자가 요청한 경우에만 릴리스 PR 을 생성하고, 병합하지 않는다.

## 변경 후 점검

- 가이드 마크다운을 수정한 경우에는 `harness run docs-writing lint <파일…>` 와 `harness run docs-writing dict scan <파일…>` 를 실행한다.
- 팩 추가, 팩 이름 변경, hook 변경이 있는 경우에는 `install/install-claude.sh` 와 `install/install-codex.sh` 를 다시 실행한다.
- 저장소 구조, 설치 구성, hook 구성이 바뀐 경우에는 `README.md` 의 해당 표를 함께 수정한다.

## 다른 세션에서의 수정

- 다른 프로젝트 세션에서 harness 파일을 수정한 경우에는 그 작업을 마칠 때 변경 목록을 사용자에게 보고한다.
- 사용자가 확인한 후 이 문서의 브랜치, 커밋, PR 규칙에 따라 `develop` 까지 병합한다.
