# K-STE

K-STE는 한국어 기술 문서 작성 기준이다. 복잡한 기술을 설명할 때 독자가 판단에 쓸 조건과 근거를 한곳에 모으고, 판단에 필요 없는 개념은 덜어 낸다. 직접 쓴 글과 영문을 옮긴 번역문에 모두 쓴다.

[소개 페이지](https://hc-kang.github.io/K-STE/) / [실제로 비교해보기](#실제로-비교해보기) / [내 글에 써 보기](#내-글에-써-보기) / [설치](#설치) / [작성 기준](docs/standard.md) / [검증 결과](#어디까지-검증했나) / [변경 기록](CHANGELOG.md)

## 실제로 비교해보기

사례마다 같은 주제를 다룬 글을 세 단으로 비교한다.

- **한국어판**은 영문 기술 문서를 번역한 페이지 두 곳에서 한 문단씩 그대로 인용한 글이다.
- **추정을 채운 한국어판**은 독자가 짐작해서 채워야 하는 내용을 한국어판 사이에 <mark>(괄호)</mark>로 끼운 글이다. 짐작이 갈리거나 확신하기 어려운 곳에는 물음표를 붙였다. 물음표가 없는 추정도 틀릴 수 있다.
- **개선안**은 한국어판과 예제, 링크한 자료를 바탕으로 어떤 조건에서 결과가 달라지는지 K-STE로 풀어 쓴 글이다. 번역에서 흐려진 뜻은 영문판과 대조해 바로잡았다. 인용한 문단의 영문판에도 없는 조건은 링크한 자료에서 찾아 썼다.

추정은 사례의 첫 문단과 인용한 문단만 읽은 독자를 가정하고 Claude Opus 5.6이 썼다. 실제 독자를 조사한 결과는 아니며, 인용한 페이지의 앞뒤를 읽으면 풀리는 곳이 많다. 개선안에는 인용한 문단에 없는 사실도 넣었으므로 추정한 내용을 확정하는 것만으로는 개선안이 되지 않는다.

### 1. MongoDB에서 영화 세 편 중 한 편만 저장된 이유

`insertMany()`로 한꺼번에 저장할 영화 세 편의 문서 번호(`_id`)는 입력 순서대로 13, 13, 14다. 한국어판의 둘째 문단은 `ordered` 옵션을 설명한 칸에서 인용했다.

**한국어판**

> 하나의 문서 삽입되었다는 점에 유의하세요. `_id: 13` 의 첫 번째 문서 성공적으로 삽입되었지만 두 번째 삽입은 실패했습니다. 이 작업은 대기열에 있는 나머지 문서를 삽입하지 않습니다.
>
> 선택 사항. `true`인 경우 삽입이 실패하면 나머지 문서를 삽입하지 않고 반환합니다. `false`인 경우 삽입이 실패하면 나머지 문서를 계속 삽입합니다. 기본값은 `true`입니다.

**추정을 채운 한국어판**

> 하나의 문서 삽입되었다는 점에 유의하세요. `_id: 13` 의 첫 번째 문서 성공적으로 삽입되었지만 두 번째 삽입은<mark>(번호 13이 겹쳐서)</mark> 실패했습니다. 이 작업<mark>(두 번째 삽입인가, `insertMany()` 전체인가?)</mark>은 대기열에 있는 나머지 문서<mark>(14번 문서)</mark>를 삽입하지 않습니다.
>
> 선택 사항. `true`인 경우 삽입이 실패하면 나머지 문서를 삽입하지 않고 반환합니다<mark>(무엇을 돌려준다는 말인가, 작업을 끝낸다는 말인가?)</mark>. `false`인 경우<mark>(입력 순서대로 저장하다가)</mark> 삽입이 실패하면 나머지 문서를 계속 삽입합니다. 기본값은 `true`입니다<mark>(그래서 위에서 14번 문서를 저장하지 않았나?)</mark>.

**개선안**

> 같은 컬렉션 안에서는 문서 번호가 서로 달라야 하므로, Inception을 13번으로 저장한 뒤 같은 번호로 The Dark Knight를 저장하려다 중복 키 오류가 났습니다. 기본 설정(`ordered: true`)에서는 첫 오류가 나면 작업이 끝나기 때문에 MongoDB는 앞서 저장한 Inception을 그대로 두고, 14번인 Interstellar의 저장은 시도하지 않았습니다.
>
> `ordered: false`로 바꾸면 MongoDB는 중복 키 오류가 나도 나머지 문서의 저장을 계속 시도합니다. 이 설정으로 실행했을 때는 Inception과 Interstellar 두 편이 저장됐지만, 입력 순서를 보장하지 않으므로 13번으로 The Dark Knight가 저장될 수도 있습니다.

추정에는 `false`일 때 ‘입력 순서대로 저장하다가’라고 적었지만 MongoDB는 이 순서를 보장하지 않는다. 그래서 개선안에서는 13번으로 저장되는 영화가 달라질 수 있다고 밝혔다.

[영화 예제](https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field) / [`ordered` 옵션](https://www.mongodb.com/ko-kr/docs/manual/reference/command/insert/#command-fields) / [DB 실행 기록](examples/insert-many/README.md)

[설치 없이 이 사례로 써 보기](#내-글에-써-보기) / [AI 답변 비교](examples/insert-many/compare.md)

### 2. Azure Service Bus에서 결제 메시지를 두 번 보냈을 때

결제 메시지가 큐(메시지 대기열)에 들어갔어도 앱이 성공 응답을 받지 못해 같은 메시지를 다시 보낼 수 있다.

**한국어판**

> 큐 또는 토픽을 만든 후에는 중복 검색을 활성화하거나 비활성화할 수 없습니다. 큐 또는 토픽을 만들 때만 수행할 수 있습니다.
>
> 항상 `MessageId` GUID일 수 있지만 식별자를 비즈니스 프로세스에 고정하면 예측 가능한 반복성이 생성되며 이는 중복 검색 기능을 효과적으로 사용하는 데 중요합니다.

**추정을 채운 한국어판**

> 큐 또는 토픽을 만든 후에는 중복 검색<mark>(같은 메시지를 찾아 버리는 기능인가, 알려만 주는 기능인가?)</mark>을 활성화하거나 비활성화할 수 없습니다. 큐 또는 토픽을 만들 때만<mark>(켜고 끄는 일을)</mark> 수행할 수 있습니다.
>
> 항상 `MessageId` GUID일 수 있지만<mark>(GUID일 때도 있다는 말인가, GUID를 써도 된다는 말인가?)</mark> 식별자를 비즈니스 프로세스에 고정하면<mark>(주문 번호 같은 업무 값으로 ID를 만든다는 말인가?)</mark> 예측 가능한 반복성<mark>(다시 보내도 같은 ID가 붙는 것)</mark>이 생성되며 이는 중복 검색 기능을 효과적으로 사용하는 데 중요합니다<mark>(`MessageId`가 같아야 중복으로 보나? 그러면 GUID로는 찾지 못하나?)</mark>.

**개선안**

> 중복 감지는 큐나 토픽을 만들 때만 켜거나 끌 수 있으며, 이 기능을 켜면 Service Bus는 받은 메시지의 식별자(`MessageId`)를 기본 10분 동안 보관합니다. 큐를 분할하지 않았다면 Service Bus는 이 기간 안에 같은 ID로 다시 보낸 메시지를 중복으로 판단해, 앱에 전송 성공을 알리고 두 번째 메시지는 버립니다.
>
> `MessageId`에 고유 식별자(GUID)를 써도 되지만, 보낼 때마다 새 GUID를 만들면 본문이 같아도 Service Bus는 두 메시지를 서로 다른 것으로 봅니다. 주문 번호와 메시지 제목을 조합해 `12345.2017/payment`처럼 ID를 정해 두면, 앱을 다시 시작해도 같은 결제 메시지에 처음과 같은 ID를 붙일 수 있습니다.

GUID를 써도 보관 기간 안에 같은 값을 붙여 다시 보내면 Service Bus가 중복을 찾는다. 이 기간은 인용한 문단에 단서가 없어 추정에도 나오지 않는다. 개선안의 ‘기본 10분’은 링크한 문서에서 찾았다.

[중복 감지 설정](https://learn.microsoft.com/ko-kr/azure/service-bus-messaging/enable-duplicate-detection) / [메시지 ID](https://learn.microsoft.com/ko-kr/azure/service-bus-messaging/duplicate-detection#how-it-works) / [분할한 큐의 조건](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection#how-it-works)

### 3. Azure Cosmos DB에서 재고가 두 번 늘어날 수 있는 이유

<details>
<summary>세 단 비교 펼치기</summary>

Microsoft의 자전거 상품 예제에서 재고를 10대 늘리는 연산(`incr`)과 가격을 `355.45`로 정하는 연산(`set`)을 각각 두 번 실행했을 때의 값을 계산했다.

**한국어판**

> 쓰기 작업의 경우 이러한 작업이 idempotent가 아니므로 SDK는 다시 시도하지 않습니다. 응답을 기다리는 동안 시간 초과가 발생하면 요청이 서비스에 도달했는지 알 수 없습니다.
>
> 동일한 요청을 한 번 보내는 것과 여러 번 연속으로 보내는 것이 같은 효과를 지니고, 서버의 상태도 동일하게 남을 때, 해당 HTTP 메서드가 멱등성을 가졌다고 말합니다.

**추정을 채운 한국어판**

> 쓰기 작업의 경우 이러한 작업<mark>(모든 쓰기인가, 일부 쓰기인가?)</mark>이 idempotent<mark>(둘째 문단의 ‘멱등성’과 같은 말인가?)</mark>가 아니므로 SDK는<mark>(오류가 나면 언제나인가, 시간이 초과됐을 때만인가?)</mark> 다시 시도하지 않습니다. 응답을 기다리는 동안 시간 초과가 발생하면 요청이 서비스에 도달했는지 알 수 없습니다<mark>(그래서 다시 보내면 두 번 실행될 수도 있나?)</mark>.
>
> 동일한 요청을 한 번 보내는 것과 여러 번 연속으로 보내는 것이 같은 효과를 지니고, 서버의 상태도<mark>(보내기 전과? 한 번 보냈을 때와?)</mark> 동일하게 남을 때, 해당 HTTP 메서드가 멱등성을 가졌다고 말합니다<mark>(그러면 `set`에는 있고 `incr`에는 없나?)</mark>.

**개선안**

> 자전거 재고가 15대일 때 10대를 더하라고 요청한 뒤 응답을 기다리다 시간이 초과되면, 서버가 재고를 늘렸는지 알 수 없습니다. 첫 요청이 서버에 도착하지 않았다면 다시 보낸 요청으로 재고가 25대가 되지만, 서버가 이미 재고를 늘리고 응답만 늦었다면 25대에서 35대로 한 번 더 늘어납니다.
>
> 가격을 `355.45`로 정하는 요청은 서버가 한 번 실행하든 두 번 실행하든 가격이 `355.45`로 같습니다. 같은 요청을 여러 번 실행해도 한 번 실행했을 때와 결과가 같은 성질을 멱등성이라고 합니다. 재고를 10대 늘리는 요청에는 멱등성이 없으므로, 응답 시간이 초과돼도 클라이언트 라이브러리(SDK)는 기본 설정에서 이 요청을 자동으로 다시 보내지 않습니다.

한국어판의 ‘이러한 작업’은 쓰기 작업 전체를 가리킨다. 하지만 가격을 정하는 `set`은 두 번 실행해도 값이 같으므로, 개선안에서는 재고를 늘리는 요청에만 멱등성이 없다고 썼다. SDK가 `set`을 다시 시도한다는 뜻은 아니다. ‘기본 설정에서’라는 조건은 인용한 문단에 단서가 없어 링크한 Java SDK 문서에서 찾았다.

[시간 초과](https://learn.microsoft.com/ko-kr/azure/cosmos-db/conceptual-resilient-sdk-applications#timeouts-and-connectivity-related-failures-http-408503) / [멱등성](https://developer.mozilla.org/ko/docs/Glossary/Idempotent) / [자전거 예제](https://learn.microsoft.com/ko-kr/azure/cosmos-db/partial-document-update) / [SDK 기본값](https://learn.microsoft.com/en-us/java/api/com.azure.cosmos.nonidempotentwriteretryoptions?view=azure-java-stable)

</details>

### 4. MongoDB에서 한 건도 저장되지 않았는지 구별하는 법

<details>
<summary>세 단 비교 펼치기</summary>

여러 문서를 한꺼번에 저장하는 `insertMany()`는 문서를 한 건도 저장하지 못했을 때와 일부만 저장했을 때 모두 오류를 반환한다.

**한국어판**

> 재시도 가능 쓰기 를 사용하면 특정 쓰기 작업이 실패할 경우 한 번만 다시 시도할 수 있습니다.
>
> MongoDB 6.1부터 재시도 가능한 쓰기의 첫 번째와 두 번째 시도가 모두 단일 쓰기를 수행하지 않고 실패하면 MongoDB는 `NoWritesPerformed` 라벨과 함께 오류를 반환합니다.

**추정을 채운 한국어판**

> 재시도 가능 쓰기 를 사용하면 특정 쓰기 작업<mark>(어떤 작업? `insertMany()`도 들어가나?)</mark>이 실패할 경우<mark>(어떤 이유로든?)</mark> 한 번만 다시 시도할 수 있습니다<mark>(앱이 직접 하나, MongoDB가 알아서 하나?)</mark>.
>
> MongoDB 6.1부터<mark>(그 전에는 라벨이 없었나?)</mark> 재시도 가능한 쓰기의 첫 번째와 두 번째 시도가 모두 단일 쓰기를 수행하지 않고<mark>(문서 한 건짜리 쓰기를 하지 않았다는 말인가, 한 건도 쓰지 못했다는 말인가?)</mark> 실패하면 MongoDB는 `NoWritesPerformed` 라벨과 함께 오류를 반환합니다<mark>(일부만 저장했으면 라벨이 없나?)</mark>.

**개선안**

> 재시도 가능한 쓰기 작업에서 네트워크 오류로 첫 요청의 결과를 받지 못하면 MongoDB 드라이버는 같은 요청을 한 번 더 보낼 수 있습니다. MongoDB가 문서를 일부 저장한 뒤 연결이 끊겼다면, 재시도까지 실패해도 첫 요청으로 저장한 문서가 남아 있을 수 있습니다.
>
> MongoDB 6.1부터는 첫 시도와 재시도를 통틀어 문서를 한 건도 저장하지 못했을 때만 오류에 `NoWritesPerformed` 라벨을 붙입니다. 이전 버전에서는 두 경우 모두 이 라벨 없이 오류를 반환했기 때문에, 앱이 오류만 보고는 한 건도 저장하지 못한 경우와 일부만 저장한 경우를 구분할 수 없었습니다.

‘단일 쓰기를 수행하지 않고’는 한 건도 쓰지 못했다는 뜻이다. 영문판(‘저장 결과표’ 링크)에는 `without a single write being performed`로 적혀 있다. `insertMany()`도 재시도 가능한 쓰기에 들어간다. 링크한 문서는 재시도하는 때로 네트워크 오류가 났을 때와 정상 프라이머리를 찾지 못할 때를 들었고, 개선안은 네트워크 오류만 다뤘다.

[쓰기 재시도](https://www.mongodb.com/ko-kr/docs/ops-manager/current/reference/resilient-application/#retryable-writes) / [오류 라벨](https://www.mongodb.com/ko-kr/docs/manual/core/retryable-writes/#error-handling) / [저장 결과표](https://www.mongodb.com/docs/manual/core/retryable-writes/#error-handling)

</details>

## 내 글에 써 보기

### 설치 없이 영화 예제로 새 설명 쓰기

같은 중복 키 오류가 났는데 한 번은 영화 한 편, 다른 한 번은 두 편이 저장됐다. 아래 요청을 복사해 AI와의 새 대화에 붙여 넣는다. 다음 실행에 대한 답변을 읽을 때는 저장되는 편수와 영화 제목을 따로 본다.

```text
자료를 근거로 독자의 질문에 바로 답한다. 질문에 대한 답과 그 이유만 쓴다.
먼저 자료에서 결론을 가르는 사실을 골라 서로 연결한다. 조건이 결과를 어떻게 바꾸는지 독자가 따라갈 수 있게 쓴다. 이때 필요한 용어와 수치, 예외는 남긴다.
자료로 결론을 낼 수 없으면 그 결론을 가르는 빠진 조건만 밝힌다. 가정은 사실과 구분한다.
문장을 하나씩 가려 본다. 그 문장이 없어도 답과 이유, 적용 범위가 같고 요청한 정보가 모두 남으면 뺀다. 뺀 내용과 점검 과정은 쓰지 않는다.
답이 끝나면 멈춘다. 자료에 없는 절차나 별도의 조언, 확인 목록을 덧붙이지 않는다.

독자와 질문 = MongoDB를 처음 쓰는 개발자다. 두 번 모두 오류 11000을 받았는데, 왜 한 번은 한 편만 저장되고 다른 한 번은 두 편이 저장됐나? 영화마다 저장에 성공했는지, 실패했는지, 시도하지 않았는지 나눠 설명하고 빈 컬렉션에 같은 입력으로 다시 실행해도 같은 영화가 남을지 알려 줘.
자료 =
MongoDB 8.0.34에서 두 번 모두 빈 컬렉션으로 시작했다. insertMany()에 Inception(13), The Dark Knight(13), Interstellar(14)를 이 순서로 넣었다. 괄호 안의 값은 문서 번호(_id)다.
한 컬렉션 안에서 같은 _id를 두 번 쓰면 중복 키 오류 11000이 난다. 오류가 나기 전에 저장한 문서는 그대로 남는다.
기본값인 ordered: true에서는 입력 순서대로 저장하다 첫 오류에서 멈춘다. ordered: false에서는 오류가 나도 나머지 문서의 저장을 계속 시도하지만 입력 순서를 보장하지 않는다.
두 번 모두 The Dark Knight에서 오류가 났다. 조회 결과 true에서는 Inception만, false에서는 Inception과 Interstellar가 남았다.
```

### ‘두 편’과 ‘같은 두 편’의 차이

[Claude Haiku](examples/insert-many/compare.md#1-haiku)는 위 요청을 받고 다음에도 같은 영화가 남는다고 답했다. 답변의 첫 두 문단을 그대로 옮기고 [실행 기록](examples/insert-many/README.md#실행-결과)과 저장 규칙에 맞게 고쳤다.

**실제 답변에서 틀린 부분**

> **답:** 같은 입력을 빈 컬렉션에서 다시 실행하면 결과는 같습니다. `ordered: true`는 Inception만, `ordered: false`는 Inception과 Interstellar가 남습니다.
>
> **이유:** Inception과 The Dark Knight의 `_id`가 모두 13입니다. 같은 컬렉션에서 같은 `_id`를 두 번 쓰면 11000 오류가 나므로, The Dark Knight는 두 실행 모두 저장에 실패합니다. 이 충돌은 입력 자체에 있으므로 다시 실행해도 바뀌지 않습니다.

**기록과 규칙을 대조해 고친 글**

> **답** 빈 컬렉션에 같은 세 편만 다시 넣고 중복 키 외에 다른 오류가 없다면, 기본 설정에서는 Inception만 남습니다. `ordered: false`에서는 이번처럼 두 편이 남지만 13번으로 저장되는 영화는 달라질 수 있습니다.
>
> **이유** 기본 설정에서는 입력 순서대로 저장하다가 The Dark Knight에서 첫 오류가 나면 멈춥니다. `ordered: false`에서는 오류가 나도 나머지 문서의 저장을 계속 시도하므로 14번을 혼자 쓰는 Interstellar가 남습니다. 이 설정에서는 입력 순서를 보장하지 않습니다. 이번에는 Inception이 13번을 먼저 썼지만, 다음에 The Dark Knight가 먼저 쓰면 Inception에서 중복 키 오류가 납니다.

[처음 받은 AI 답변](examples/insert-many/response.md) / [같은 입력에서 가능한 두 결과](examples/insert-many/README.md#같은-입력-두-가지-결과) / [기록만으로는 알 수 없는 저장 순서](examples/insert-many/README.md#interstellar를-오류-뒤에-저장했을까)

자기 자료를 쓸 때는 [처음 다섯 줄](skills/k-ste/references/explain.md#복사해서-쓰는-지침)을 그대로 두고 `독자와 질문`, `자료`만 바꾼다. 답변에서 “항상”, “다음에도”가 나온 문장은 이번 기록을 가리고 읽어 본다. [어떤 조건과 규칙이 그 결론을 뒷받침하는지](docs/standard.md#k6-이번-결과와-다음-실행) 설명할 수 있어야 한다.

### 다섯 줄 지침의 효과와 한계

Claude Haiku와 Sonnet에 영화 예제의 질문 두 개를 각각 보냈다. 같은 모델에 같은 질문과 자료를 주고 처음 다섯 줄만 넣거나 뺐다. 지침을 뺀 답변 네 편은 모두 문서 번호를 바꾸는 방법까지 제안했다. 지침을 넣은 네 편은 독자가 묻지 않은 저장 방법을 덧붙이지 않았다.

재실행 결과를 묻자 두 모델의 답이 갈렸다. Sonnet은 두 답변 모두 13번 영화가 바뀔 수 있는 이유를 설명했다. Haiku는 두 답변 모두 같은 영화가 남는다고 먼저 단정했다. 지침을 뺀 답변에서만 뒤늦게 예외를 언급했다.

[두 모델의 답변 여덟 편 비교](examples/insert-many/compare.md) / [시험 조건과 검수 기록](evals/results/it62-movies/RESULTS.md)

### 설치한 스킬로 이체 전후의 잔액 설명하기

PostgreSQL에서 Alice가 Bob에게 100을 이체했다. 두 계좌의 합은 이체 전에도 800이고 이체 후에도 800이다. 그런데 계좌별로 잔액을 읽어 더하니 900이 나왔다. 이체의 절반만 저장된 걸까?

출금과 입금은 함께 확정됐다. 다만 Alice의 잔액은 이체 전에 읽었고, Bob의 잔액은 이체 후에 읽었다. 그러면 보낸 100이 Alice의 잔액 500에도, Bob의 잔액 400에도 들어 있다. 100을 두 번 센 셈이다.

이체 방향은 그대로 두고 Bob부터 조회했더니 합이 700이었다. Bob의 300에는 아직 100이 들어오지 않았고 Alice의 400에서는 이미 100이 빠졌기 때문이다.

두 실험 모두 한 트랜잭션에서 조회문을 두 번 실행했다. 이때 쓴 `Read Committed`에서는 조회문마다 시작할 때까지 확정된 값을 읽는다. 두 조회 사이에 다른 트랜잭션이 이체를 확정했으므로 첫 조회에서는 이체 전 잔액을, 둘째 조회에서는 이체 후 잔액을 읽었다.

[조회 순서와 설정을 바꾼 세 번의 실행](examples/read-committed/README.md) / [실행 기록](examples/read-committed/observed.txt)

<details>
<summary>설치한 스킬에 보낸 요청 펼치기</summary>

[스킬을 설치](#설치)한 뒤 새 대화에 복사한다.

```text
k-ste 스킬의 references/explain.md를 먼저 읽고 아래 요청에 답해 줘.
PostgreSQL에서 두 계좌 사이에 100을 한 번 이체했어. 이체 전후에 두 계좌를 한 번에 합산한 값은 각각 800인데, 두 번 조회한 잔액을 더하니 900이야. 트랜잭션을 처음 쓰는 동료가 이체의 절반만 저장된 거냐고 묻는데 왜 차이가 나는지 설명해 줘.

자료
처음에 Alice의 잔액은 500, Bob의 잔액은 300이다. 다른 입출금은 없다. 조회용 트랜잭션에서 Alice의 잔액을 먼저 읽었다. 그 뒤 별도 트랜잭션이 Alice에게서 100을 빼고 Bob에게 100을 더한 변경 두 개를 함께 확정했다. 이체가 확정된 뒤 Bob의 잔액을 읽었다. 두 잔액은 같은 조회용 트랜잭션에서 읽었다. 이 조회에 쓴 Read Committed에서는 각 SELECT가 시작할 때까지 확정된 값을 읽는다. 두 계좌의 이름은 서로 다르다.
```

</details>

[처음 받은 답변](examples/read-committed/response.md) 중 하나는 합계가 900인 이유를 맞히고도 두 조회를 서로 다른 트랜잭션에서 했다고 썼다. 그래서 위 자료에는 두 번 모두 같은 트랜잭션에서 조회했다고 명시했다.

요청 첫 줄에는 [설명 파일](skills/k-ste/references/explain.md)을 지정했다. [첫 줄만 바꿔 받은 답변 네 편](examples/read-committed/installed.md)을 보면 스킬 이름만 썼을 때는 Haiku와 Sonnet이 모두 설정 변경을 권했다. 파일까지 읽은 Sonnet은 900이 나온 이유를 설명하고 끝냈다. Haiku는 이때도 조회 코드와 설정 변경을 덧붙였다.

### 기존 문단 다듬기

기존 문단을 [다듬을 때](skills/k-ste/references/rewrite.md)는 원문의 사실과 조건을 모두 보존한다. 스킬을 [설치](#설치)했다면 아래 요청에 다듬을 문단을 붙인다. 스킬 없이 웹 채팅을 쓴다면 [기본 지침](prompts/system-prompt.md#짧은판)을 요청 앞에 붙인다. 번역문이라면 번역하기 전의 글도 함께 붙인다.

```text
이 문단을 K-STE로 다듬어 줘. 기술 용어, 조건, 예외, 수치는 그대로 남겨 줘.
근거가 부족해서 뜻을 확정할 수 없는 부분은 다듬을 문단의 표현을 그대로 남기고 물어봐.
```

## 설치

프로젝트 폴더에서 다음 명령을 실행하면 [최신 정식판](https://github.com/HC-kang/K-STE/releases/latest)의 스킬을 설치한다. 실험용 태그만 올리거나 `main`의 문서를 고쳐도 설치할 파일은 바뀌지 않는다.

```sh
npx skills@1.11.0 add https://github.com/HC-kang/K-STE/releases/latest/download/k-ste.zip --skill k-ste
```

`1.11.0`은 [설치 도구](https://github.com/vercel-labs/skills/blob/v1.11.0/package.json)의 버전이다. 이 도구에는 Node.js 22.20.0 이상이 필요하다. `npx`가 `skills` 패키지를 설치할지 물으면 패키지 이름과 버전을 확인하고 `y`를 입력한다.

환경에 따라 일부 선택 화면을 건너뛸 수 있다. 설치할 곳을 미리 정했다면 [명령에서 에이전트와 범위를 지정](docs/install.md#프로젝트에-설치하기)해도 된다.

- **에이전트** 목록에서 `Codex`나 `Claude Code`처럼 사용할 도구를 고른다. 스페이스바로 선택을 바꾸고 Enter를 누른다.
- **설치 범위**에서 지금 연 프로젝트에만 쓰려면 `Project`를, 내 계정의 여러 프로젝트에서 쓰려면 `Global`을 고른다.
- **설치 방식**에서 여러 에이전트가 같은 파일을 읽게 하려면 `Symlink`를 고른다. 설치 경로와 대상을 확인하고 `Yes`를 누른다. 설치가 끝난 뒤 `find-skills`를 추가할지 물으면 `No`를 골라도 K-STE는 그대로 남는다.

이전에 저장소 주소로 설치했다면 [최신 정식판으로 전환](docs/install.md#k-ste만-갱신하기)할 때 같은 범위에 한 번 다시 설치한다. 팀에서 모두 같은 판을 써야 한다면 [버전을 지정](docs/install.md#특정-버전-설치하기)한다.

[설치 위치와 파일 확인](docs/install.md#설치-위치와-파일-확인하기) / [버전별 변경 기록](CHANGELOG.md)

설치 후 새 대화에서 스킬을 직접 부르려면 [Codex](https://developers.openai.com/codex/skills)에서는 요청 앞에 `$k-ste`를, [Claude Code](https://code.claude.com/docs/en/skills)에서는 `/k-ste`를 붙인다. [새 설명을 부탁할 때](docs/install.md#새-설명을-부탁할-때)는 어떤 파일을 읽었는지도 확인할 수 있다.

### 매번 적용하려면

스킬만 설치하면 [요청에 따라 스킬을 읽지 않을 수 있다](evals/results/it63-discovery/RESULTS.md). 모든 요청에 기본 규칙을 적용하려면 [기본 짧은판](prompts/system-prompt.md#짧은판)을 에이전트의 상시 지침에 넣는다. 자료로 새 기술 설명을 자주 쓴다면 [설명 파일을 읽게 하는 문장](docs/install.md#새-설명을-부탁할-때)도 붙인다.

| 환경 | 기본 지침 | 재작성과 검수 |
|---|---|---|
| Claude Code | `CLAUDE.md`에 짧은판 | 스킬 |
| Codex, Cursor | `AGENTS.md`에 짧은판 | 스킬 |
| ChatGPT, Claude.ai, Gemini | 개인 지침에 짧은판 | 프로젝트 또는 Gem 지침에 전체판 |
| Slack 봇, API | 시스템 프롬프트에 전체판 | 전체판 |

스킬 없이 기술 설명을 자주 쓰면 [기술 설명용 짧은판](prompts/explain-short.md)을 단독으로 쓸 수 있다. [기존 스킬과 함께 시험했을 때](evals/results/it61-install/RESULTS.md)는 기본 짧은판과 기술 설명용 짧은판 모두 16쌍 중 13쌍이 검수를 통과했다.

## 어디까지 검증했나

[설치한 스킬의 설명 지침을 바꿔 본 결과](evals/results/it91-focusref/RESULTS.md), 조건을 바꾼 문제에서 독자 모델의 첫 선택은 기존판과 후보 모두 20건 전부 정답이었다. 그런데 글에서 필요한 근거를 바로 읽을 수 있고, 틀린 결론이나 근거 밖의 주장, 묻지 않은 설명이 없는 글은 기존판 13편, 후보 9편이었다. 기존판을 유지했다.

[새 설명을 쓰는 실험](evals/results/it57-focus/RESULTS.md)에서 세 기준을 모두 지킨 글은 한 줄 지시로 썼을 때 12편 중 5편, 위의 다섯 줄 지침으로 썼을 때 12편 중 11편이었다.

| 검수 기준 | 한 줄 | 다섯 줄 |
|---|---:|---:|
| 필요한 관계 세 가지를 모두 남겼다 | 12/12 | 12/12 |
| 미리 고른 주변 정보 두 가지를 모두 뺐다 | 7/12 | 12/12 |
| 근거 없는 결론을 더하지 않았다 | 8/12 | 11/12 |

한 줄 지시는 “한국어 업무 글은 명확하고 정확하게, 독자가 오해하지 않게 쓴다”였다. 자료 6개에 Claude 두 모델이 각각 답했다. Codex가 작성 모델과 지침을 가린 채 [출력 전문](evals/results/it57-focus/data.json)을 검수했다. 차이는 주로 Haiku에서 났다. 위 비교에 쓴 공식 문서는 이 실험에 쓰지 않았다.

[처음 보는 사례에 원리를 적용하는 시험](evals/results/it58-transfer/RESULTS.md)에서 모델 독자는 한 줄 지시로 쓴 글을 읽고 64문제 중 58개를 맞혔다. 다섯 줄 지침에서는 60개를 맞혔다. 차이가 미리 정한 4개에 못 미쳤다. 사람이 더 정확히 읽거나 시간을 절약했는지는 아직 확인하지 못했다.

- [다섯 번의 후속 실험](evals/results/NOTES.md#64-68차-실행-기록과-보장-범위)에서 지침과 질문, 검수 방법을 바꿨다. 이번 결과를 다음에도 보장한다고 단정한 오류가 남아 기존 요청을 유지했다.
- [만료된 문서의 조회 기록](examples/ttl/README.md#유효-기간이-60초인데-100초-뒤에도-보일까)에서는 유효 기간이 같은 두 문서를 각각 약 100초 뒤에 조회했을 때 결과가 달랐다.
- [회의록의 중간을 건너뛴 사례](evals/reader/exp/X17-partial/README.md#소제목을-건너뛰면-표-잘림을-누가-확인하게-되는가)에서는 담당자의 이름이 빠지자 두 모델 모두 그 앞에 적힌 사람의 업무로 잘못 읽었다. 앞부분이나 소제목만 읽을 때 빠지는 조건도 따로 살폈다.
- [업무 판단 시험](evals/transfer/effort.md)에서는 같은 독자가 두 판을 읽고 판단할 때 정확도와 소요 시간, 다시 읽은 횟수를 비교한다.
- [전체 평가 기록](evals/README.md)에는 시험별 입력과 결과, 한계가 있다.

## 작성과 검수 자료

- [측정한 적 없는 50ms는 어디서 나왔을까?](docs/standard.md#측정한-적-없는-50ms는-어디서-나왔을까)에서 PostgreSQL의 두 함수가 같은 네 값으로 75백분위를 다르게 계산하는 이유를 설명한다.
- [기술 설명 작성 기준](docs/standard.md)에 결론, 근거, 범위와 예외를 점검하는 방법을 정리했다.
- [문장 규칙 K0-K15](skills/k-ste/SKILL.md)가 서로 충돌하면 의미를 보존하는 K0를 우선한다.
- [한국어 표현 사전](skills/k-ste/references/meaning.md)에서 표현에 따라 조건과 범위가 어떻게 달라지는지 비교할 수 있다.
- [용어집 예시](docs/glossary.md)와 [변경 절차](CONTRIBUTING.md)는 팀의 용어와 검수 기준을 정할 때 쓴다.

## 범위와 출처

K-STE는 한국어 업무 글을 대상으로 한다. 홍보 문구와 창작 글은 적용 범위에서 제외한다. K-STE는 독자적으로 작성한 공개 초안이다. 공인 표준이 아니며 ASD-STE100을 번역한 문서도 아니다.

[ASD-STE100 Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=45)의 기술 용어 원칙과 [한국어 정밀 언어 사례](docs/research/2026-10-17-korean-precision-language.md)를 참고했다. [사람 독자 연구](docs/research/2026-11-06-human-reader-evidence.md)와 [기관 보고서 형식](docs/research/2026-11-14-institutional-report-formats.md)도 검토했다. 그 밖에 [SimpleEnglish](https://github.com/AminBlg/SimpleEnglish), [ko-ste](https://github.com/fivestar1103/ko-ste), [ste-ko](https://github.com/beamonic/ste-ko)도 참고했다.

K-STE의 라이선스는 [MIT](LICENSE)다. 인용한 문단은 2026년 12월 29일에 MongoDB 매뉴얼과 Ops Manager 문서, Microsoft Learn, MDN Web Docs의 한국어판과 대조했다. Microsoft Learn의 문단은 기계 번역이고 MDN의 문단은 커뮤니티 번역이다. MongoDB의 번역 방식은 확인하지 못했다. 각 사례 아래의 첫 두 링크는 문단을 인용한 순서대로 배치했다.
