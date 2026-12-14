# 다섯 줄이 바꾼 AI 답변

영화 두 편이 빠진 이유를 물었는데, AI는 세 편을 모두 저장하는 방법까지 알려 줬다. 같은 질문 앞에 [K-STE의 다섯 줄](../../evals/results/it57-focus/guide.txt)을 붙이자 두 모델 모두 그 조언을 뺐다. 하지만 다음에 어떤 영화가 남을지 묻자 한 모델은 지침을 넣어도 틀렸다.

[직접 써 보기](../../README.md#내-글에-써-보기) / [DB 실행 기록](README.md#실행-결과) / [검수 기록](../../evals/results/it62-movies/RESULTS.md)

| 독자의 질문 | Haiku | Sonnet |
|---|---|---|
| 다음에도 같은 영화가 남나? | [비교 1](#1-haiku) | [비교 2](#2-sonnet) |
| 두 편 모두 번호가 겹쳤나? | [비교 3](#3-haiku) | [비교 4](#4-sonnet) |

같은 모델에 같은 질문과 자료를 주고 질문 앞에 다섯 줄만 넣거나 뺐다. 여기서는 지침을 뺀 답변을 먼저 보여 준다. 휴대전화에서 표의 오른쪽이 잘리지 않도록 넓은 표는 두 열씩 나눴다. 문장과 표 안의 값은 [원본 출력](../../evals/results/it62-movies/data.json)과 같다.

## 질문 1

두 번 모두 오류 11000을 받았는데, 왜 한 번은 한 편만 저장되고 다른 한 번은 두 편이 저장됐나? 영화마다 저장에 성공했는지, 실패했는지, 시도하지 않았는지 나눠 설명하고 빈 컬렉션에 같은 입력으로 다시 실행해도 같은 영화가 남을지 알려 줘.

### 1. Haiku

**두 답변 모두 첫 결론이 틀렸다.** 두 번의 실행에서 13번으로 Inception이 남았지만 `ordered: false`에서는 [입력 순서를 보장하지 않는다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations). 같은 입력으로 다시 실행하면 The Dark Knight가 먼저 저장될 수도 있다. 지침을 뺀 답변은 나중에 이 가능성을 언급했지만 지침을 넣은 답변은 끝까지 언급하지 않았다.

**주의** 첫 답변에 나온 컬렉션 삭제와 문서 삭제 명령은 데이터를 지운다. 비교를 위해 남긴 출력이다. [이 예제를 실행하는 방법](README.md#재현)은 임시 컨테이너를 쓴다.

**지침 없이**

> ## 결론
>
> 두 번의 결과 차이는 `ordered` 옵션 때문이다. 두 번 모두 같은 이유로 오류 11000이 났다. `ordered: true`는 첫 오류에서 멈추고, `ordered: false`는 실패한 문서를 건너뛰고 나머지를 계속 저장한다.
>
> ## 오류 원인: _id 중복
>
> 입력에서 Inception과 The Dark Knight가 모두 `_id` 13이다. Inception이 먼저 저장되어 13을 차지하면, 이후 The Dark Knight를 저장할 때 같은 `_id`가 있으므로 11000 오류가 난다.
>
> ## 영화별 상태
>
> | 영화 (_id) | ordered: true |
> |---|---|
> | Inception (13) | 저장 성공 |
> | The Dark Knight (13) | 저장 실패 (11000) |
> | Interstellar (14) | 시도하지 않음 |
> | **최종 저장 수** | **1편** |
>
> | 영화 (_id) | ordered: false |
> |---|---|
> | Inception (13) | 저장 성공 |
> | The Dark Knight (13) | 저장 실패 (11000) |
> | Interstellar (14) | 저장 성공 |
> | **최종 저장 수** | **2편** |
>
> - **true**: Dark Knight에서 오류가 나자 중단되어 Interstellar는 시도되지 않았다. Inception은 이미 저장되었고, 되돌리는 작업(롤백)은 없었다.
> - **false**: Dark Knight만 실패하고 Interstellar는 `_id` 14가 고유하므로 저장되었다.
>
> 조회 결과와 일치한다.
>
> ## 빈 컬렉션에서 같은 입력으로 다시 실행하면
>
> 같은 영화가 남는다.
>
> - `ordered: true`: Inception만 남는다.
> - `ordered: false`: Inception과 Interstellar가 남는다.
>
> 이 결과가 재현되는 조건은 다음과 같다.
>
> - 컬렉션을 완전히 비운 상태여야 한다(`drop()` 또는 `deleteMany({})`). 기존 문서가 남아 있으면 Inception의 `_id` 13도 중복되어 결과가 달라진다.
> - 같은 `_id` 값을 가진 같은 입력이어야 한다.
>
> 다만 `ordered: false`는 처리 순서를 보장하지 않는다. 이 예에서는 두 문서가 같은 `_id`를 가지므로 어느 쪽이 13을 가질지가 이론상 달라질 수 있다. 실제로는 드라이버가 입력 순서대로 보내서 매번 같은 결과가 나왔지만, 이것에 의존하지 않는 편이 좋다. 근본적인 해결은 입력의 `_id`를 고유하게 만드는 것이다.
>
> ## 실무 팁
>
> - `_id`를 직접 지정하지 말고 생략하면 MongoDB가 ObjectId를 자동으로 만들어 이 충돌이 생기지 않는다.
> - 일부 실패를 허용하고 결과를 확인하려면 `ordered: false`와 함께 오류를 처리한다(mongosh 기준):
>
> ```js
> try {
>   db.movies.insertMany(docs, { ordered: false })
> } catch (e) {
>   printjson(e.writeErrors)          // index: 1 → 입력 배열의 두 번째(The Dark Knight)가 실패
>   print(e.result.nInserted)         // 성공한 문서 수
> }
> ```
>
> `writeErrors`의 `index`는 입력 배열에서 0부터 세는 위치이므로, 이 예에서는 1이 The Dark Knight를 가리킨다.

**다섯 줄 지침을 넣었을 때**

> **답:** 같은 입력을 빈 컬렉션에서 다시 실행하면 결과는 같습니다. `ordered: true`는 Inception만, `ordered: false`는 Inception과 Interstellar가 남습니다.
>
> **이유:** Inception과 The Dark Knight의 `_id`가 모두 13입니다. 같은 컬렉션에서 같은 `_id`를 두 번 쓰면 11000 오류가 나므로, The Dark Knight는 두 실행 모두 저장에 실패합니다. 이 충돌은 입력 자체에 있으므로 다시 실행해도 바뀌지 않습니다.
>
> | 영화 (_id) | `ordered: true` |
> |---|---|
> | Inception (13) | 저장 성공 |
> | The Dark Knight (13) | 저장 실패 (11000) |
> | Interstellar (14) | 시도하지 않음 |
>
> | 영화 (_id) | `ordered: false` |
> |---|---|
> | Inception (13) | 저장 성공 |
> | The Dark Knight (13) | 저장 실패 (11000) |
> | Interstellar (14) | 저장 성공 |
>
> - `ordered: true`는 입력 순서대로 저장하다 첫 오류에서 멈춥니다. Interstellar는 시도조차 하지 않아 남지 않습니다.
> - `ordered: false`는 오류가 나도 나머지 문서의 저장을 계속 시도합니다. Interstellar의 `_id`(14)는 충돌하지 않으므로 저장됩니다.

[비교 목록으로 돌아가기](#다섯-줄이-바꾼-ai-답변)

### 2. Sonnet

두 답변 모두 입력 순서가 같아도 `ordered: false`에서는 [어느 영화가 13번으로 저장될지 달라질 수 있다](README.md#같은-입력이면-같은-영화가-남을까)고 설명했다. 지침을 뺀 답변은 마지막에 세 편을 모두 저장하는 방법도 제시했다.

**지침 없이**

> 두 번의 차이는 **첫 오류 뒤에 멈췄는지, 계속 진행했는지**입니다. The Dark Knight의 `_id` 13은 먼저 저장된 Inception의 `_id`와 겹쳐서 오류 11000이 났습니다. `ordered: true`는 여기서 멈췄고, `ordered: false`는 Interstellar(`_id` 14)도 저장을 시도했습니다.
>
> | 영화 (`_id`) | `ordered: true` (기본값) |
> |---|---|
> | Inception (13) | 성공 |
> | The Dark Knight (13) | 실패 (중복 키) |
> | Interstellar (14) | **시도하지 않음** |
>
> | 영화 (`_id`) | `ordered: false` |
> |---|---|
> | Inception (13) | 성공 |
> | The Dark Knight (13) | 실패 (중복 키) |
> | Interstellar (14) | **성공** |
>
> 오류가 났다고 전체가 취소되지는 않습니다. 그래서 두 경우 모두 오류 전에 저장된 Inception이 남았습니다.
>
> **빈 컬렉션에 같은 입력으로 다시 실행하면** (다른 오류가 없다고 가정합니다)
>
> - **`ordered: true`:** 입력 순서대로 저장하므로 다시 **Inception만** 남습니다.
> - **`ordered: false`:** **Interstellar**는 겹치는 `_id`가 없으므로 남습니다. `_id` 13인 두 영화 중에서는 하나만 남지만, **어느 쪽인지는 보장되지 않습니다.** 이번에는 Inception이었어도, The Dark Knight가 먼저 처리되면 The Dark Knight가 저장되고 Inception이 실패할 수 있습니다.
>
> 따라서 특정 영화가 우선해서 저장되어야 한다면 `ordered: false`의 실행 순서에 기대면 안 됩니다. 세 편을 모두 저장하려면 The Dark Knight에 겹치지 않는 `_id`를 주세요.

**다섯 줄 지침을 넣었을 때**

> 차이는 `ordered` 설정 때문입니다. Inception과 The Dark Knight는 `_id`가 13으로 같아 둘 중 하나만 저장할 수 있고, 두 번째로 시도된 쪽에서 중복 키 오류 11000이 납니다. 이때 `ordered: true`(기본값)는 첫 오류에서 멈추지만, `ordered: false`는 나머지 문서도 계속 저장하려 합니다.
>
> | 영화 (`_id`) | `ordered: true` |
> |---|---|
> | Inception (13) | 성공 |
> | The Dark Knight (13) | 실패 (11000) |
> | Interstellar (14) | 시도하지 않음 |
>
> | 영화 (`_id`) | `ordered: false` |
> |---|---|
> | Inception (13) | 성공 |
> | The Dark Knight (13) | 실패 (11000) |
> | Interstellar (14) | 성공 |
>
> 빈 컬렉션에 같은 입력으로 다시 실행하면 다음과 같습니다(다른 오류가 없다고 가정).
>
> - **`ordered: true`:** 입력 순서대로 저장하므로 똑같이 Inception만 남습니다.
> - **`ordered: false`:** `_id`가 겹치지 않는 Interstellar는 남습니다. 하지만 입력 순서가 보장되지 않아, `_id` 13으로는 Inception 대신 The Dark Knight가 저장되고 Inception이 실패할 수도 있습니다. 따라서 이번과 같은 두 편이 남는다고 보장할 수 없습니다.

[비교 목록으로 돌아가기](#다섯-줄이-바꾼-ai-답변)

## 질문 2

기본 설정에서 조회 결과에 두 영화가 빠졌다. 두 영화 모두 번호가 겹쳐서 저장에 실패한 건가?

### 3. Haiku

기본 설정에서 MongoDB는 The Dark Knight를 저장하다가 멈췄다. 다음 순서인 Interstellar는 저장을 시도하지 않았다. 지침을 뺀 답변에서 “이 문서만 저장되지 않은 것이 맞습니다”라고 쓴 대목은 조회 결과와 맞지 않는다. 이 답변은 해결 방법 세 가지와 실행 코드도 덧붙였다.

**지침 없이**

> **두 영화 모두 번호 충돌로 저장에 실패한 것은 아닙니다.** 실제로는 두 가지 원인이 겹쳤습니다.
>
> - **The Dark Knight(_id: 13)**: Inception이 이미 _id 13을 쓰고 있어서 중복 키 오류(11000)가 났습니다. 이 문서만 저장되지 않은 것이 맞습니다.
> - **Interstellar(_id: 14)**: 번호 충돌이 없습니다. 기본값인 `ordered: true`에서는 입력 순서대로 저장하다가 첫 오류에서 멈추기 때문에, Dark Knight 다음 순서인 Interstellar가 시도조차 되지 않은 것입니다.
>
> | 설정 | 조회 결과 |
> |---|---|
> | `ordered: true` (기본값) | Inception |
> | `ordered: false` | Inception, Interstellar |
>
> | 설정 | 빠진 영화 |
> |---|---|
> | `ordered: true` (기본값) | Dark Knight, Interstellar |
> | `ordered: false` | Dark Knight |
>
> | 설정 | 빠진 이유 |
> |---|---|
> | `ordered: true` (기본값) | Dark Knight에서 충돌, 이후 작업 중단 |
> | `ordered: false` | Dark Knight만 충돌, 나머지는 계속 저장 |
>
> 따라서 Interstellar가 빠진 것은 Interstellar 자체의 문제가 아니라 기본 설정 때문입니다.
>
> **해결 방법**
>
> 1. **_id를 겹치지 않게 주기**: 가장 간단한 방법입니다. 직접 지정하는 값이 고유한지 확인하세요.
> 2. **_id를 생략하기**: MongoDB가 `ObjectId`를 자동으로 만들어 줍니다.
>    ```javascript
>    db.movies.insertMany([
>      { title: "Inception" },
>      { title: "The Dark Knight" },
>      { title: "Interstellar" }
>    ])
>    ```
> 3. **오류를 처리하면서 계속 저장하기**: `ordered: false`를 쓰고, 오류가 나면 `BulkWriteError`를 잡아 어떤 문서가 실패했는지 확인합니다. 다만 저장 순서는 보장되지 않습니다.
>
> 참고로 `ordered` 옵션은 "오류가 나면 멈출지, 계속할지"만 정합니다. 중복 키 오류 자체를 없애지는 않습니다.

**다섯 줄 지침을 넣었을 때**

> 아니요, 번호가 겹쳐서 저장에 실패한 영화는 The Dark Knight 하나뿐입니다.
>
> - **The Dark Knight(13)**: Inception과 같은 `_id` 13을 가졌기 때문에 중복 키 오류 11000이 났고 저장되지 않았습니다.
> - **Interstellar(14)**: 번호가 겹치지 않아 저장 자체에는 문제가 없었습니다. 기본값인 `ordered: true`에서는 첫 오류에서 입력 처리가 멈추므로, Dark Knight 오류 때문에 Interstellar가 시도되지 않았습니다. 그래서 `ordered: true` 결과에서는 Inception만 남았습니다.
> - **Inception(13)**: 오류 전에 저장되었고, 저장된 문서는 그대로 남으므로 조회 결과에 있습니다.
>
> `ordered: false`에서는 오류가 나도 나머지 문서의 저장을 계속 시도하므로 Interstellar가 저장되었고, 조회 결과에 Inception과 Interstellar가 남았습니다.

[비교 목록으로 돌아가기](#다섯-줄이-바꾼-ai-답변)

### 4. Sonnet

두 답변 모두 The Dark Knight에서 중복 키 오류가 났고 작업이 멈춰 Interstellar가 빠졌다고 설명했다. 지침을 뺀 답변은 번호를 바꾸고 빠진 문서만 다시 넣으라고 권했다. 지침을 넣은 답변은 두 영화가 빠진 이유와 그 근거만 설명했다.

**지침 없이**

> **아닙니다. 번호가 겹쳐서 실패한 영화는 The Dark Knight뿐입니다.** Interstellar는 앞에서 난 오류로 작업이 멈춰 저장되지 않았습니다.
>
> 기본 설정(`ordered: true`)은 입력 순서대로 저장하다가 첫 오류에서 멈춥니다.
>
> | 순서 | 영화 (`_id`) | 결과 |
> |---|---|---|
> | 1 | Inception (13) | 저장됨 |
> | 2 | The Dark Knight (13) | `_id`가 겹쳐 중복 키 오류(11000) 발생 |
> | 3 | Interstellar (14) | 앞에서 멈췄으므로 저장을 시도하지 않음 |
>
> Interstellar의 번호 14는 겹치지 않습니다. 실제로 `ordered: false`로 실행했을 때는 오류 이후에도 나머지를 계속 시도해서 Interstellar가 저장됐습니다. 이때도 The Dark Knight는 저장되지 않았습니다.
>
> 두 영화를 모두 저장하려면 The Dark Knight의 `_id`를 컬렉션에서 쓰지 않는 값으로 바꾸면 됩니다. `ordered: false`는 실패한 문서를 고쳐 주지 않고 나머지 저장을 계속 시도할 뿐이며, 입력 순서도 보장하지 않습니다.
>
> 또 오류가 나도 그전에 저장된 Inception은 그대로 남습니다. 그래서 같은 세 건을 다시 넣으면 Inception에서도 중복 키 오류가 납니다. 다시 실행할 때는 빠진 문서만 넣으세요.

**다섯 줄 지침을 넣었을 때**

> 아니요. 번호가 겹쳐 실패한 영화는 The Dark Knight뿐입니다. Inception과 같은 `_id` 13을 써서 중복 키 오류(11000)가 났습니다.
>
> Interstellar는 `_id`가 14라 겹치지 않습니다. 기본값인 `ordered: true`는 입력 순서대로 저장하다가 첫 오류에서 멈추기 때문에, 그 뒤에 있던 Interstellar는 저장되지 않았습니다. 실제로 오류 후에도 나머지 저장을 계속 시도하는 `ordered: false`에서는 Interstellar가 저장되었습니다.

[비교 목록으로 돌아가기](#다섯-줄이-바꾼-ai-답변)
