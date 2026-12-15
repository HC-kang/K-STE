# K-STE 변경 제안과 검증

규칙 변경은 독자가 틀리게 이해할 수 있는 문장 하나에서 시작한다. 기존 규칙이 언제 실패하고 후보가 왜 그 실패를 줄이는지 다른 사람이 다시 확인할 수 있게 기록한다.

## 제안할 때

```text
독자와 독자가 내려야 할 판단 =
원자료와 출처, 사용 가능한 범위 =
문제가 생긴 규칙 번호와 판 =
지금 문장과 가능한 오독 =
바꿀 문장 =
답이 바뀌는 최소한의 조건과 두 사례의 정답 =
바꿔도 답이 유지돼야 하는 대조 사례 =
근거가 부족해서 결론을 내릴 수 없는 사례 =
```

개인정보나 공개할 수 없는 자료는 올리면 안 된다. 가상 사례로 바꿀 때는 오독을 일으킨 관계를 보존한다. 한 조직 안에서만 쓰는 상태명은 [팀 용어집](docs/glossary.md)에 먼저 기록한다.

## 규칙을 바꿀 때

1. [측정 기록](evals/results/NOTES.md)에서 같은 가설을 시험했는지 찾는다. 일반 규칙, 장르별 권고, 분야별 정의 중 어디를 바꿀지 정한다.
2. 새 실험 폴더의 `PREREG.md`에 기준 커밋, 바꿀 문장, 비교 조건, 독자, 정답, 탈락 조건, 재시도 범위를 먼저 기록한다. 예문과 평가 문제는 분리한다.
3. [스킬](skills/k-ste/SKILL.md), [짧은판과 전체판](prompts/system-prompt.md)을 함께 검토한다. 짧은판은 1,500자, 스킬 본문은 6,478자를 넘으면 안 된다. 규칙을 더하면 같은 경로에서 그만큼 줄인다. 지운 표현이 막던 오류도 다시 시험한다.
4. 같은 실행에서 기존판과 후보판을 번갈아 잰다. 서로 다른 날의 점수를 전후 비교에 쓰면 안 된다. 적어도 새 글과 재작성을 구분한다. 원자료, 질문, 답, 판정 근거, 실패한 예도 남긴다.
5. [기술 설명 기준](docs/standard.md)으로 사실을 대조한다. [독자 시험](evals/transfer/README.md)에서 새 사례와 반례를 읽힌다. 특정 표현이 줄었다는 이유만으로 독자 이해도가 높아졌다고 결론 내리면 안 된다.
6. 조건마다 채택 여부를 기록한다. 기준을 넘지 못하면 기존판을 유지한다. 문제를 고친 뒤에는 어떤 기준을 왜 바꿨는지 적고 새 표본으로 잰다. 설치판 사이의 차이와 실패한 조건도 기록한다.

## 판을 관리할 때

- 같은 규칙의 예시를 고칠 때는 기존 ID를 유지한다. 다른 뜻으로 바꿀 때는 이전 정의와 새 정의, 적용되는 판을 나란히 기록한다. 폐기한 ID를 다른 뜻으로 재사용하면 안 된다.
- 배포를 제안할 때는 기준 커밋, 적용할 파일, 결과 보고서, 알려진 오독, 이전 판으로 돌아갈 방법을 함께 적는다. 팀에서 특정 판을 지정해야 하면 커밋과 용어집 판을 함께 보관한다.
- 새 판이 독자의 결론을 바꾼 사례가 나오면 우선 그 사례의 원자료와 두 출력, 사용한 규칙 판을 대조한다. 의미 손실을 재현하면 그 판의 사용을 보류하고 검증한 이전 판으로 되돌린다.

### 버전 번호를 정할 때

[버전별 변경 기록](CHANGELOG.md)은 배포한 스킬과 복사용 지침을 기준으로 쓴다. 실험 번호는 배포판 번호와 따로 관리한다. README나 평가 기록만 바꿀 때는 태그를 만들지 않는다.

| 바뀐 내용 | 버전 예 |
|---|---|
| 공개판에 처음 붙인 번호 | `v0.4.0` |
| 기존 규칙의 오류 수정 | `v0.4.1` |
| 검증한 규칙이나 기능 추가 | `v0.5.0` |
| 핵심 규칙과 호환 범위 확정 | `v1.0.0` |
| 1.x와 호환되지 않는 변경 | `v2.0.0` |

[유의적 버전](https://semver.org/lang/ko/)을 따른다. 1.0.0부터는 기존 규칙 ID의 뜻과 의무 강도, 스킬 이름과 공개한 파일 경로를 호환 범위에 포함한다. 호환되지 않는 변경에는 이전 판을 쓰는 사람이 무엇을 바꿔야 하는지 적어야 한다. 0.x에서 이 범위가 달라지면 가운데 번호를 올리고 차이를 기록한다.

## 정식판을 배포할 때

1. 실험은 별도 브랜치에서 한다. `main`에는 설치해도 되는 스킬을 유지한다. [사전 기준](#규칙을-바꿀-때)을 통과하지 못하거나, 의미 보존 성능이 낮아지거나, 근거 없는 주장이 늘면 후보를 배포하면 안 된다. 규칙을 추가하려면 같은 조건에서 어떤 오류가 얼마나 줄었는지 기록해야 한다.
2. [변경 기록](CHANGELOG.md)에 버전, 변경 내용, 직전 공개판과의 비교, 알려진 한계, 설치 방법을 적는다. 이전 판과 내용이 같다면 같은 파일을 밝힌다. 배포할 커밋을 확정한 뒤 아래 명령으로 검사한다. `build_release.py`는 지정한 커밋에서만 파일을 읽고 새 폴더를 만든다.

   ```sh
   python3 -m unittest discover -s scripts
   python3 -m unittest discover -s evals/transfer
   work=$(mktemp -d)
   python3 scripts/build_release.py HEAD "$work/assets"
   ```

3. `k-ste.zip`에 있는 파일과 복사용 지침을 커밋과 대조한다. 검증한 커밋에 `v숫자.숫자.숫자` 형식의 주석 태그를 붙이고 그 태그를 GitHub에 올린다. 이미 공개한 태그를 다른 커밋으로 옮기거나 같은 이름으로 다시 배포하면 안 된다.
4. 같은 태그에서 파일을 다시 만들고 `SHA256SUMS`를 앞서 만든 값과 대조한다. GitHub Release의 초안에 해당 버전의 변경 기록과 생성한 다섯 파일을 모두 넣는다. [최신 정식판 주소](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases#linking-to-the-latest-release)는 파일 이름으로 찾으므로 버전마다 `k-ste.zip`이라는 이름을 유지해야 한다.
5. 파일이 모두 올라간 뒤에만 정식판을 공개하고 `Latest`로 지정한다. 시험판은 `Latest`로 지정하면 안 된다. 이미 공개한 판에 오류가 있으면 이전 정식판을 다시 `Latest`로 지정하고 수정판에는 새 번호를 붙인다.
6. 빈 프로젝트에서 [최신 정식판](docs/install.md#프로젝트에-설치하기)과 [태그를 지정한 판](docs/install.md#특정-버전-설치하기)을 따로 설치한다. 두 설치 폴더와 태그의 `skills/k-ste`를 대조한다. 최신 정식판으로 설치한 곳에서 [갱신](docs/install.md#k-ste만-갱신하기)한 뒤에도 같은 파일이 남는지 확인한다.

## 같은 글을 두 사람이 따로 검수할 때

[59-61차 비교 도구](evals/results/it59-contrast/run.py)는 원자료와 글만 있는 검수표를 만든다. 판 이름, 작성 모델, 기존 판정은 표에 넣지 않는다. 아래 명령은 61차를 예로 든다. 60차는 `--install` 대신 `--scope`를 쓴다. 59차는 두 옵션을 모두 뺀다.

1. 아래 명령으로 빈 검수표 두 개를 만든다. 기존 파일은 덮어쓰지 않는다.

   ```sh
   python3 evals/results/it59-contrast/run.py --install sheet --out /tmp/kste-a.json
   python3 evals/results/it59-contrast/run.py --install sheet --out /tmp/kste-b.json
   ```

2. 검수자마다 파일 하나와 [사전 판정 기준](evals/results/it61-install/PREREG.md)을 준다. 각자 `tasks`의 원자료와 정답표를 읽는다. `articles`에서 같은 문제의 글을 찾아 `findings`만 채운다. 원자료나 정답표에서 해석이 갈리면 해당 문항의 판정을 멈추고 근거를 따로 기록한다.
3. 통과한 글은 `null`을 `"통과"`로 바꾼다. 고칠 글에는 `{"G":"분모에서 기권표를 빼는 근거가 빠졌다."}`처럼 이유를 적는다. 결론은 A, 근거는 G, 관련 없는 정보는 X로 기록한다. 여러 종류를 함께 적을 수 있다. 재작성에서 의미를 잃은 경우는 R만 쓴다. 항목을 비워 두면 도구가 집계를 중단한다.
4. 두 사람이 처음 작성한 파일을 따로 보관한다. 다음 명령으로 통과 여부가 일치한 비율과 불일치한 번호를 확인한다.

   ```sh
   python3 evals/results/it59-contrast/run.py --install compare --review /tmp/kste-a.json --second /tmp/kste-b.json
   ```

통과 여부가 일치한 글 수를 검수한 글 수로 나눈다. 두 사람이 모두 고치라고 했지만 지적한 오류의 종류가 다른 경우도 표시한다. 같은 종류 안에서 이유가 다른 경우에는 검수자가 직접 읽고 대조한다. 일치율이 90% 미만이면 먼저 기준이나 원자료에서 해석이 갈린 이유를 찾는다. 일치율이 높아도 둘 중 한 명이 수정을 요구한 글을 그대로 통과시킬 수는 없다. 같은 기록을 복사하면 의미가 없는 값이 나온다. 도구는 두 사람이 독립적으로 검수했는지 확인할 수 없다.

기존 검수 기록과 대조할 때만 `--review`와 그 경로를 뺀다. 한 사람의 검수 결과로 실험별 수치를 계산하려면 `compare` 대신 `report`를 쓰고 `--second`와 그 경로를 뺀다. 59-61차 공개 결과는 한 검수자의 기록이다.

## 이번 기록과 다음 실행을 검수할 때

[64-69차의 수집기](evals/results/it64-guarantee/run.py)에서 `sheet`는 판과 모델을 가린 검수표를 만든다. 아래 예는 65차다. 다른 실험을 보려면 `--split` 자리에 표의 옵션을 넣는다.

| 비교 | 옵션 |
|---|---|
| [64차. 반례를 찾는 지침](evals/results/it64-guarantee/PREREG.md) | 옵션 생략 |
| [65차. 기록과 예측을 나누는 지침](evals/results/it65-record/PREREG.md) | `--split` |
| [66차. 스킬 본문의 K6](evals/results/it66-k6/PREREG.md) | `--skill` |
| [67차. 검수 요청](evals/results/it67-review/PREREG.md) | `--review` |
| [68차. 질문과 자료의 구성](evals/results/it68-input/PREREG.md) | `--grouped` |
| [69차. 기술 설명과 표현 참고 자료](evals/results/it69-references/PREREG.md) | `--references` |

66차는 [기준 커밋](https://github.com/HC-kang/K-STE/tree/9468811d)이 있어야 한다. 68차의 검수표에는 같은 문제의 두 판에 원래 질문과 자료를 제시한다. 입력 형식과 답변의 표 형식은 채점하지 않는다. 69차는 [기존 참고 자료](https://github.com/HC-kang/K-STE/tree/63614e2f)와 [후보](https://github.com/HC-kang/K-STE/tree/d1aabb7d)가 모두 있어야 한다.

1. 다음 명령으로 새 검수표를 만든다.

   ```sh
   python3 evals/results/it64-guarantee/run.py --split sheet --out /tmp/kste-65.json
   ```

2. [판정 기준](evals/results/it65-record/PREREG.md)을 읽는다. 각 `question`의 질문과 자료를 `text`와 대조한다. `findings`만 위와 같은 형식으로 채운다. 첫 문장이 허용하는 결론도 따로 본다. 예를 들어 실행 기록만 보고 다음에도 같은 순서로 끝난다고 썼다면 `{"A":"기록 한 건으로 다음 순서를 단정했다."}`로 적는다.
3. 다음 명령으로 집계한다. 자신의 판정과 공개 판정을 구분하려면 먼저 이 명령을 실행한 뒤 `--ratings`와 경로를 뺀 결과와 비교한다. 질문이나 답변이 달라졌거나 판정이 빠졌으면 집계할 수 없다.

   ```sh
   python3 evals/results/it64-guarantee/run.py --split report --ratings /tmp/kste-65.json
   ```

4. 두 검수자가 빈 표를 따로 채웠다면 다음 명령으로 판정이 갈린 글을 찾는다. 첫 검수표 대신 공개 판정을 쓰려면 `--ratings`와 그 경로를 뺀다.

   ```sh
   python3 evals/results/it64-guarantee/run.py --split compare --ratings /tmp/kste-65.json --second /tmp/kste-65-b.json
   ```

   통과 여부가 같은데 오류 종류나 근거 문구가 다르면 그 차이도 표시한다. 두 검수자가 같은 문제를 다르게 표현했을 수 있다. [검수 기준](docs/standard.md#검수-결과를-남기는-방법)에 따라 원자료와 두 판정을 함께 읽고 결정한다.

## 설치한 스킬의 답변을 검수할 때

70-91차는 스킬이 실제로 읽은 파일, 글의 근거, 새 질문에 대한 답을 나눠 기록한다. 아래 명령은 75차 자료를 쓴다. 차수를 바꾸려면 `--state` 대신 표의 옵션을 쓴다. 이 비교에는 기준 커밋들이 있는 Git 저장소가 필요하다.

| 시험 | 옵션 |
|---|---|
| [70차. 설명 파일 연결](evals/results/it70-explain/PREREG.md) | 옵션 없음 |
| [71차. 업무 설명](evals/results/it71-conditions/PREREG.md) | `--conditions` |
| [72차. 적용 범위](evals/results/it72-routing/PREREG.md) | `--routing` |
| [73차. 첫 문장의 조건](evals/results/it73-first/PREREG.md) | `--first` |
| [74차. 범위와 단위](evals/results/it74-scope/PREREG.md) | `--scope` |
| [75차. 단계별 상태](evals/results/it75-state/PREREG.md) | `--state` |
| [76차. 변경 전후의 적용 범위](evals/results/it76-pr/PREREG.md) | `--pr` |
| [76차. 별도 PR 8편](evals/results/it76-pr/pr.json) | `--pr-extra` |
| [77차. 별도 PR 16편](evals/results/it77-heading/PREREG.md) | `--heading-extra` |
| [78차. 대상과 조건](evals/results/it78-target/PREREG.md) | `--target` |
| [78차. 별도 PR 20편](evals/results/it78-target/PREREG.md) | `--target-extra` |
| [79차. 별도 PR 20편](evals/results/it79-evidence/PREREG.md) | `--evidence-extra` |
| [80차. 별도 PR 20편](evals/results/it80-only/PREREG.md) | `--only-extra` |
| [81차. 별도 PR 24편](evals/results/it81-copy/PREREG.md) | `--copy-extra` |
| [82차. 별도 PR 24편](evals/results/it82-topic/PREREG.md) | `--topic-extra` |
| [83차. 별도 PR 24편](evals/results/it83-pair/PREREG.md) | `--pair-extra` |
| [84차. 별도 PR 24편](evals/results/it84-format/PREREG.md) | `--format-extra` |
| [85차. 별도 PR 24편](evals/results/it85-retain/PREREG.md) | `--retain-extra` |
| [86차. 별도 PR 24편](evals/results/it86-title/PREREG.md) | `--title-extra` |
| [87차. 별도 PR 24편](evals/results/it87-body/PREREG.md) | `--body-extra` |
| [88차. 별도 PR 24편](evals/results/it88-subject/PREREG.md) | `--subject-extra` |
| [88차. 설치판 설명](evals/results/it88-subject/PREREG.md) | `--subject` |
| [89차. 별도 PR 24편](evals/results/it89-preserve/PREREG.md) | `--preserve-extra` |
| [89차. 설치판 설명](evals/results/it89-preserve/PREREG.md) | `--preserve` |
| [90차. 설명 파일 지정](evals/results/it90-reference/PREREG.md) | `--reference` |
| [91차. 조건과 중간값](evals/results/it91-focusref/PREREG.md) | `--focusref` |

90차와 91차에서는 두 판의 설명 요청 첫 줄에 같은 파일 이름을 쓴다. 공통 규칙과 장르별 틀이 바뀌면 수집과 검증을 중단한다. 스킬 이름만 부른 70-89차와 구분한다.

두 시험의 수집기와 검증 도구는 제품별 실행 코드와 관측값도 사전 등록 커밋과 대조한다. 제품을 직접 실행하려면 Docker와 Python이 있는 환경에서 아래 명령을 쓴다. 버전이 다르면 첫 줄의 버전 번호와 각 제품의 계산 결과를 구분해 비교한다.

```sh
sh evals/results/it90-reference/check-facts.sh | diff - evals/results/it90-reference/observed.txt
sh evals/results/it91-focusref/check-facts.sh | diff - evals/results/it91-focusref/observed.txt
```

1. 아래 명령으로 작성 모델과 판을 가린 글을 만든다. `sheet`는 기존 파일을 덮어쓰지 않는다.

   ```sh
   python3 evals/results/it70-explain/run.py --state sheet --out /tmp/kste75.json
   ```

2. 두 검수자가 [판정 기준](evals/results/it70-explain/guide.txt)과 [시험별 조건](evals/results/it75-state/PREREG.md)을 읽고 번호마다 판정과 근거를 별도 JSON 파일에 쓴다. 각자 판정을 마치기 전에는 공개 판정을 보지 않는다.
3. 두 파일을 대조한다. `--ratings`와 두 파일 이름을 빼면 저장소에 있는 두 판정을 비교한다. 다른 점을 검토할 때도 작성 모델과 판은 보이지 않는다.

   ```sh
   python3 evals/results/it70-explain/run.py --state compare --ratings /tmp/kste75-a.json /tmp/kste75-b.json
   ```

4. 판정이 다른 글만 같은 형식으로 `decisions.json`에 기록한다. 판정을 바꾼 근거나 남은 이견을 함께 적는다. `report`는 각 검수자의 집계와 조정 결과를 따로 보여 준다. 별도 실험에서는 `--dir`로 원본 응답과 `first.json`, `second.json`, `decisions.json`을 담은 폴더를 지정한다.

## 로컬 검사

저장소 루트에서 다음 명령을 실행한다. 이 검사에는 외부 모델이나 계정이 필요 없다.

```sh
python3 evals/score.py --self-test
python3 -m unittest discover -s evals/transfer
python3 -m unittest discover -s evals/reader/exp/X17-partial
python3 evals/results/it55-explain/run.py report
python3 evals/results/it56-guide/run.py report
python3 evals/results/it56-guide/run.py --focus report
python3 evals/results/it58-transfer/run.py report
python3 evals/results/it59-contrast/run.py report
python3 evals/results/it59-contrast/run.py --scope report
python3 evals/results/it59-contrast/run.py --install report
python3 evals/results/it64-guarantee/run.py report
python3 evals/results/it64-guarantee/run.py --split report
python3 evals/results/it64-guarantee/run.py --review report
python3 evals/results/it64-guarantee/run.py --grouped report
python3 examples/insert-many/check.py
git diff --check
```

이 검사는 도구와 저장한 응답을 검증한다. 새로 쓴 글의 의미가 맞는지, 사람이 이해했는지는 별도로 검증해야 한다.

기준 커밋이 있는 Git 저장소에서는 59-61차 명령의 `report`를 `verify`로 바꾸면 비교에 사용한 지침, 자료, 호출 순서와 사전 등록을 복원해 기록한 해시값과 대조한다. 66차는 `python3 evals/results/it64-guarantee/run.py --skill report`로 집계한다.

70-91차의 원본 답변과 독자 시험, 판정은 아래 명령으로 대조한다. `--all`은 저장한 기록만 읽는다. `verify`는 사전 등록 문서와 정답, 검수 기준이 들어 있는 문제 파일을 각 후보 커밋과 대조한다. 모델에는 정답과 검수 기준을 보내지 않는다. 점수에서 제외한 [이체 조건 비교](examples/read-committed/response.md), 이체 요청의 첫 줄을 바꿔 본 [공개판](examples/read-committed/installed.md)과 [시험판](evals/results/it90-reference/ledger.md), [메모로 작성한 PR](evals/results/it85-retain/RESULTS.md)의 입력도 해당 판의 스킬과 대조한다. 한 차수를 고를 때는 `--all` 대신 [시험별 옵션](#설치한-스킬의-답변을-검수할-때)을 쓴다.

```sh
python3 evals/results/it70-explain/run.py --all verify
python3 evals/results/it72-routing/recheck.py
python3 evals/results/it72-routing/recheck.py --direct
```

70-91차의 `collect`, `probe`와 `recheck.py --collect`는 외부 모델을 호출한다. 다른 결과와 섞이지 않도록 새 폴더에 저장한다. 예를 들어 75차와 같은 조건으로 다시 측정하려면 Claude Code에 로그인한 환경에서 다음 명령을 쓴다. 별도 PR 시험은 표에 적은 편수만큼 글을 요청하고 `probe`를 실행하지 않는다. 한 번의 설명 시험에서 기본 호출은 글 작성 72건, 독자 응답 50건이다. 73차의 추가 비교인 `recheck.py --direct --collect`는 별도 폴더에서 10건을 호출한다.

```sh
work=$(mktemp -d)
python3 evals/results/it70-explain/run.py --state collect --dir "$work"
python3 evals/results/it70-explain/run.py --state sheet --dir "$work" --out "$work/sheet.json"
python3 evals/results/it70-explain/run.py --state probe --dir "$work"
```

두 검수자가 이 폴더의 `sheet.json`을 읽고 각자 위의 검수 절차를 따른다. 저장소의 기존 번호는 같은 질문, 같은 모델, 같은 판에 다시 쓰인다. 응답 내용은 달라질 수 있으므로 새 판정을 저장해야 한다.

HTML을 바꿀 때는 Chrome과 Playwright로 실제 사용 과정까지 확인할 수 있다. 아래 명령은 처음에 Playwright를 내려받을 수 있다. 검사는 브라우저의 네트워크를 끄고 임시 폴더에 만든 질문지를 사용한다. Chrome을 다른 경로에 설치했다면 `CHROME_BIN`에 실행 파일 경로를 지정한다.

```sh
uv run --no-project --with playwright python evals/transfer/smoke_browser.py
```
