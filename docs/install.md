# K-STE 설치와 갱신

한 번만 설명을 써 보려면 [영화 예제 요청](../README.md#내-글에-써-보기)을 복사하면 된다. 코딩 에이전트에서 스킬을 불러 쓰려면 아래에서 설치 범위와 에이전트를 고른다.

## 프로젝트에 설치하기

프로젝트 폴더에서 실행한다. [Skills CLI](https://github.com/vercel-labs/skills/blob/v1.11.0/docs/commands.md)의 선택 화면이 생략돼도 `--project`로 설치 범위를, `--agent`로 에이전트를 지정할 수 있다. `--yes`는 Skills CLI의 확인 질문을 건너뛰므로 설치 전에 폴더와 명령을 확인한다.

**Codex에서 쓸 때**

```sh
npx skills add HC-kang/K-STE --skill k-ste --agent codex --project --yes
```

**Codex와 Claude Code에서 함께 쓸 때**

```sh
npx skills add HC-kang/K-STE --skill k-ste --agent codex claude-code --project --yes
```

시험한 환경에서 Codex는 프로젝트의 `.agents/skills/k-ste`를 읽었다. 두 에이전트를 함께 고르면 `.claude/skills/k-ste`가 같은 폴더를 가리켰다. `.agents/skills`를 함께 쓰는 다른 에이전트도 이 스킬을 찾을 수 있다.

## 내 계정의 여러 프로젝트에서 쓰기

위 명령에서 `--project`를 `--global`로 바꾼다. 예를 들어 Claude Code에서 쓸 때는 다음 명령을 실행한다.

```sh
npx skills add HC-kang/K-STE --skill k-ste --agent claude-code --global --yes
```

## 설치 위치와 파일 확인하기

프로젝트에 설치했다면 프로젝트 폴더에서 `npx skills list`를 실행한다. 내 계정에 설치했다면 `npx skills list --global`을 실행한다. 목록의 `k-ste` 항목에서 경로, 에이전트, 출처(`HC-kang/K-STE`)를 확인한다.

설치하거나 갱신한 뒤 새 대화에서 아래 요청을 보낸다. [스킬 본문](../skills/k-ste/SKILL.md) 하나와 [참고 자료](../skills/k-ste/references/) 다섯 개를 모두 읽을 수 있는지 확인한다. Hermes에서 갱신 성공 메시지가 떴지만 `rewrite.md`와 `word-swaps.md`가 빠졌던 적이 있다.

```text
설치한 k-ste에서 아래 파일을 하나씩 열어 파일 이름과 첫 제목을 알려 줘.
읽을 수 없으면 읽지 못한 파일 이름과 오류를 그대로 알려 줘.

SKILL.md
references/explain.md
references/genres.md
references/meaning.md
references/rewrite.md
references/word-swaps.md
```

목록에 K-STE가 없으면 현재 폴더와 설치 범위를 먼저 대조한다. 목록에는 있는데 파일이 빠졌다면 같은 범위와 에이전트를 지정해 다시 설치하고 여섯 파일을 다시 확인한다.

## K-STE만 갱신하기

목록에서 확인한 설치 범위에 맞는 명령 하나를 쓴다. 설치한 파일을 직접 고쳤다면 갱신 전에 그 변경분을 따로 보관한다.

| 설치 범위 | 명령 |
|---|---|
| 현재 프로젝트 | `npx skills update k-ste --project` |
| 내 계정 | `npx skills update k-ste --global` |

갱신 후 새 대화에서 다시 확인한다. 모든 요청에 쓸 기본 규칙은 [상시 지침](../README.md#매번-적용하려면)에 따로 넣는다.
