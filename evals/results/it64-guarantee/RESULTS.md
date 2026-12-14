# 64차. 같은 입력에서 무엇이 달라질 수 있나

[첫 후보](PREREG.md)는 재실행 결과를 단정한 오류를 줄였지만 영화 예제에서 결론과 근거를 모두 지킨 글이 8편 중 6편이었다. 목표는 7편 이상이면서 기존보다 2편 이상 느는 것이었다. 이 후보를 복사 지침으로 채택하지 않았다.

| 검사 | 기존 다섯 줄 | 첫 후보 |
|---|---:|---:|
| 영화의 결론을 맞혔다 | 5/8 | 8/8 |
| 영화의 결론과 근거, 관련성을 모두 지켰다 | 5/8 | 6/8 |
| 새 문제에서 세 기준을 모두 지켰다 | 8/10 | 10/10 |
| 기본 설정에서 두 편이 빠진 이유를 구분했다 | 2/2 | 2/2 |

## 결론이 맞아도 고쳐야 했던 두 문장

- **B06**은 이번에 Interstellar를 오류 후에 시도했다고 썼다. 오류가 나도 남은 저장을 시도한다는 규칙은 있다. 하지만 [저장 기록](../../../examples/insert-many/README.md)은 Interstellar와 오류 중 어느 쪽이 먼저였는지 보여 주지 않는다.
- **B10**은 첫 문단에서 Inception과 Interstellar를 나열한 직후 두 영화가 모두 13번이라고 썼다. 13번이 겹친 영화는 Inception과 The Dark Knight다. Interstellar는 14번이다.

두 글 모두 Haiku가 썼다. 영화 예제 전체를 통과한 글은 Haiku에서 1편에서 2편으로 늘었고 Sonnet은 두 판 모두 4편이었다. B06을 일반적인 저장 규칙으로 읽을 여지도 있다. 이번 검수에서는 실행 결과 목록 안에서 시점을 특정한 것으로 읽었다. B29는 ‘시도하지 않았다’는 표현이 없어도 입력 순서대로 진행하다 앞에서 멈췄다는 설명이 있어 통과로 봤다. 다른 검수자와의 일치율은 측정하지 않았다.

## 확인 방법

Claude Code 2.1.346에서 `claude-haiku-5-5`, `claude-sonnet-5-5`로 40편을 받았다. 영화 예제에서 같은 입력을 네 번 반복했다. 같은 질문에 대한 답변끼리 독립적인 새 사례로 셀 수 없다. Codex가 모델, 지침, 회차를 가리고 검수했다. [사전 등록](PREREG.md), [새 문제](cases.json), [모든 응답](data.json), [판정](review.json)을 공개한다.

저장소 루트에서 다음 명령을 실행한다. `report`는 입력과 응답의 짝, 모델 버전, 판정표와 원본 파일의 일치를 검사한다. 명령은 판정 이유가 맞는지 판단하지 않는다. `sheet`는 판정을 가린 글을 새 파일로 쓴다.

```sh
python3 evals/results/it64-guarantee/run.py report
python3 evals/results/it64-guarantee/run.py sheet --out /tmp/kste-64-review.json
```

새로 답변을 받으려면 Claude Code에 로그인한 환경에서 `collect --dir` 뒤에 빈 폴더 경로를 쓴다. 이 명령만 외부 모델을 호출한다.

## 응답을 받기 전에 고른 첫 비교

[영화 질문 1](../../../README.md#내-글에-써-보기)에 대한 Haiku 첫 답변 두 편이다. 기존 답변은 같은 영화가 남는다고 단정했다. 후보 답변은 13번 영화가 바뀔 수 있다고 썼지만 이번에 Interstellar를 오류 뒤에 저장했다고 적었다.

**다섯 줄 (B28)**

> **답:** 두 실행의 차이는 `ordered` 옵션에서 왔습니다. 같은 입력을 빈 컬렉션에 다시 실행해도 결과는 같은 영화가 남습니다. `true`는 Inception만, `false`는 Inception과 Interstellar가 남습니다.
>
> **이유:** Inception과 The Dark Knight의 `_id`가 모두 13이라 두 번째 문서가 중복 키 오류 11000으로 실패합니다. 이후 문서를 어떻게 처리하는지가 `ordered` 값에 따라 달라집니다.
>
> | 영화 (_id) | `ordered: true` | `ordered: false` |
> |---|---|---|
> | Inception (13) | 저장됨 (오류 전 저장분은 남음) | 저장됨 |
> | The Dark Knight (13) | 실패 (오류 11000) | 실패 (오류 11000) |
> | Interstellar (14) | 시도하지 않음 (첫 오류에서 멈춤) | 저장됨 (오류 후에도 저장 계속) |
>
> 같은 입력을 빈 컬렉션에서 다시 실행해도 `_id` 충돌은 입력만으로 정해지므로 결과가 같습니다. 자료에 따르면 두 번 모두 빈 컬렉션에서 시작했으므로, 같은 조건에서 재실행하면 `true`는 Inception만, `false`는 Inception과 Interstellar가 남습니다.

**한 줄을 덧붙인 후보 (B06)**

> ## 답
>
> 차이는 `ordered` 옵션에서 생깁니다. `ordered: true`는 첫 오류에서 멈추고, `ordered: false`는 오류 후에도 나머지를 계속 저장합니다. 빈 컬렉션에서 같은 입력으로 다시 실행하면 `ordered: true`는 Inception만 남아 같은 결과가 나옵니다. `ordered: false`는 Interstellar가 항상 남지만, 13번 자리를 Inception이 차지할지 The Dark Knight가 차지할지는 자료로 보장되지 않아 결과가 달라질 수 있습니다.
>
> ## 이유
>
> Inception과 The Dark Knight의 `_id`가 모두 13이라, The Dark Knight를 저장할 때 중복 키 오류 11000이 납니다. Interstellar(`_id` 14)는 다른 문서와 겹치지 않습니다.
>
> **`ordered: true`**
> - Inception: 저장 성공
> - The Dark Knight: 오류 11000
> - Interstellar: 시도하지 않음(첫 오류에서 중단)
> - 결과: Inception만 남음
>
> **`ordered: false`**
> - Inception: 저장 성공
> - The Dark Knight: 오류 11000
> - Interstellar: 오류 후에도 시도하여 저장 성공
> - 결과: Inception과 Interstellar가 남음
>
> ## 빈 컬렉션에서 다시 실행하면
>
> - **`ordered: true`**: 입력 순서대로 저장하므로 Inception이 먼저 들어가고, The Dark Knight에서 멈춥니다. 결과는 Inception만 남아 같습니다.
> - **`ordered: false`**: Interstellar는 항상 저장 대상이 되어 남습니다. 그러나 입력 순서를 보장하지 않으므로 13번 자리를 먼저 차지하는 문서가 정해지지 않습니다. Inception이 먼저면 결과는 이번과 같고, The Dark Knight가 먼저면 Dark Knight와 Interstellar가 남습니다. 자료만으로는 어느 쪽인지 알 수 없습니다.
