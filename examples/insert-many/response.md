# 영화 예제의 AI 답변

[복사할 요청](../../README.md#내-글에-써-보기) / [DB 실행 기록](README.md#실행-결과)

> 기본값인 `ordered: true`에서는 첫 오류에서 멈춰 한 편만 저장됐습니다. `ordered: false`에서는 오류가 나도 나머지 영화의 저장을 계속 시도해 두 편이 저장됐습니다.
>
> 두 번 모두 Inception이 문서 번호(`_id`) 13을 먼저 사용했습니다. 그래서 같은 번호를 쓴 The Dark Knight에서 중복 키 오류 11000이 났습니다. 오류가 나도 이미 저장한 영화는 그대로 남습니다.

| 영화 | `true` | `false` |
|---|---|---|
| Inception(13) | 성공 | 성공 |
| The Dark Knight(13) | 실패 | 실패 |
| Interstellar(14) | 시도하지 않음 | 성공 |

> 빈 컬렉션에 같은 입력으로 다시 실행하면 `ordered: true`에서는 입력 순서대로 저장하므로 Inception만 남습니다. `ordered: false`에서는 저장 순서를 보장하지 않으므로 Interstellar와 번호가 13인 두 영화 중 먼저 저장된 한 편이 남습니다.

## 실행 기록과 대조하기

기본 설정의 [조회 결과](observed.jsonl)에는 The Dark Knight와 Interstellar가 모두 빠져 있지만, MongoDB가 저장에 실패한 영화는 The Dark Knight 한 편뿐이다. MongoDB는 이 영화를 저장할 때 중복 키 오류가 나자 작업을 멈췄다. 그래서 다음 영화인 Interstellar를 저장하려는 시도도 하지 않았다.

`ordered: false`로 실행했을 때는 Inception과 Interstellar가 남았다. MongoDB는 이 설정에서 [입력 순서를 보장하지 않는다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations). 따라서 빈 컬렉션에 같은 입력으로 다시 실행하면 13번으로 The Dark Knight가 저장될 수도 있다.

답변에서 “오류가 나도”는 오류가 나면 어떻게 동작하는지를 설명한다. 이번에 [Interstellar를 오류 뒤에 저장했는지](README.md#interstellar를-오류-뒤에-저장했을까)는 조회 결과만으로 알 수 없다.

## 답변을 받은 방법

2026년 12월 14일에 AI 에이전트에게 [영화 예제 요청](../../README.md#내-글에-써-보기)을 보냈다. 외부 자료나 도구를 쓰지 않고 한국어로 답해 달라고 했다. 작은 화면에서 두 설정을 함께 볼 수 있도록 답변 표의 열 제목에서만 `ordered:`를 뺐다.
