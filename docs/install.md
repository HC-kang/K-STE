# K-STE 설치와 갱신

한 번만 설명을 써 보려면 [영화 예제 요청](../README.md#내-글에-써-보기)을 복사하면 된다. 코딩 에이전트에서 스킬을 불러 쓰려면 아래에서 설치 범위와 에이전트를 고른다.

이름으로 찾을 때는 `npx skills find k-ste`를 실행하고 출처가 `hc-kang/k-ste`인지 확인한다. [skills.sh 소개](https://www.skills.sh/hc-kang/k-ste/k-ste)와 [GitHub의 스킬](../skills/k-ste/SKILL.md)이 다를 때는 설치한 파일을 확인한다.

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

## 새 설명을 부탁할 때

[이체 예제의 요청](../README.md#설치한-스킬로-이체-전후의-잔액-설명하기)을 새 대화에 붙인다. 답변에서 두 번 조회한 값이 각각 언제의 잔액인지 찾는다. 900이라는 답만 맞혔다면 돈을 받은 계좌를 먼저 조회했을 때 왜 700이 되는지 같은 설명으로 판단할 수 없다.

Claude Code에 [기존 공개판](https://github.com/HC-kang/K-STE/tree/1793bbe5/skills/k-ste)만 설치하고 스킬 이름을 부른 [설명 요청 200건](../evals/results/NOTES.md#70-89차-설치한-스킬이-독자에게-남긴-계산과-추론)에서 두 모델은 매번 스킬 본문을 받았지만 설명 파일을 읽지 않았다. 같은 판을 설치하고 아래처럼 첫 줄에 파일 경로를 쓴 [설명 요청 20건](../evals/results/it90-reference/RESULTS.md)에서는 두 모델이 매번 파일을 읽었다. 두 시험의 질문은 서로 다르다.

```text
k-ste 스킬의 references/explain.md를 먼저 읽고 아래 요청에 답해 줘.
```

그 아래에 독자가 본 현상과 알고 싶은 점, 근거 자료를 붙인다. 에이전트의 도구 기록에서 `references/explain.md`를 연 결과를 찾는다. [같은 질문에서 첫 줄만 바꾼 시험](../examples/read-committed/installed.md)에서는 파일을 지정했을 때만 두 모델이 설명 파일을 읽었다. [다른 판의 스킬](../evals/results/it73-first/RESULTS.md)에서 Haiku는 이름을 생략해도 다섯 번 모두 읽었다. 파일을 읽어도 답변에 오류가 남을 수 있다.

스킬을 설치하고 매번 파일 이름을 쓰고 싶지 않다면 `AGENTS.md`나 `CLAUDE.md`의 [기본 짧은판](../prompts/system-prompt.md#짧은판) 뒤에 아래 문장을 붙일 수 있다.

```text
자료로 새 기술 설명을 쓸 때는 k-ste 스킬의 `references/explain.md`를 읽는다. 표현에 따라 조건이나 범위가 달라질 때는 같은 스킬의 `references/meaning.md`를 참고한다.
```

[기존 글을 다듬을 때](../README.md#기존-문단-다듬기)는 원문과 원문에서 유지할 범위를 준다.

## 설치 위치와 파일 확인하기

프로젝트에 설치했다면 프로젝트 폴더에서 `npx skills list`를 실행한다. 내 계정에 설치했다면 `npx skills list --global`을 실행한다. 목록의 `k-ste` 항목에서 경로, 에이전트, 출처(`HC-kang/K-STE`)를 확인한다.

설치하거나 갱신한 뒤 새 대화에서 아래 요청을 보낸다. [스킬 본문](../skills/k-ste/SKILL.md) 하나와 [참고 자료](../skills/k-ste/references/) 다섯 개를 모두 읽을 수 있는지 확인한다.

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

목록에 K-STE가 없으면 현재 폴더와 설치 범위를 먼저 대조한다. 목록에는 있는데 파일이 빠졌다면 내려받는 도중 오류가 있었는지 확인한다. 오류를 해결한 뒤 같은 범위와 에이전트를 지정해 다시 설치하고 여섯 파일을 대조한다.

## K-STE만 갱신하기

목록에서 확인한 설치 범위에 맞는 명령 하나를 쓴다. 설치한 파일을 직접 고쳤다면 갱신 전에 그 변경분을 따로 보관한다.

| 설치 범위 | 명령 |
|---|---|
| 현재 프로젝트 | `npx skills update k-ste --project` |
| 내 계정 | `npx skills update k-ste --global` |

갱신 후 새 대화에서 다시 확인한다. 모든 요청에 쓸 기본 규칙은 [상시 지침](../README.md#매번-적용하려면)에 따로 넣는다.

## Hermes가 갱신에 성공했는데 일부 파일을 읽지 못할 때

Hermes에서 `hermes skills update k-ste`가 성공했다고 표시했지만 `Files`에는 여섯 파일 중 세 개만 나온 적이 있다. 다시 내려받을 때는 GitHub API 요청 한도 오류가 났다. 이 오류가 보이면 한도가 회복된 뒤 갱신하고, 파일 목록과 실제로 읽히는 내용을 모두 확인한다.

저장소를 직접 내려받았다면 같은 버전의 파일이 모두 있는지 비교할 수 있다. macOS와 Linux에서 설치 경로가 `~/.hermes/skills/writing/k-ste`라면 저장소 루트에서 다음 명령을 실행한다. 다른 곳에 설치했다면 두 번째 경로를 바꾼다.

```sh
diff -qr skills/k-ste "$HOME/.hermes/skills/writing/k-ste"
```

두 폴더가 같으면 출력 없이 끝난다. 한쪽에만 파일이 있거나 내용이 다르면 파일 이름이 나온다.
