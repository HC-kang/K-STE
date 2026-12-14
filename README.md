# K-STE

K-STE는 한국어 기술 문서 작성 기준이다. 복잡한 기술을 설명할 때 독자가 판단에 쓸 조건과 근거를 한곳에 모으고, 판단에 필요 없는 개념은 덜어 낸다.

[내 글에 써 보기](#내-글에-써-보기) / [설치](#설치) / [작성 기준](docs/standard.md) / [검증 결과](#어디까지-검증했나)

AS-IS에는 한국어 공식 문서의 문단이나 목록 항목을 그대로 실었다. TO-BE에서는 문서 곳곳에 흩어진 설명을 모아 어떤 조건에서 결과가 달라지는지 풀어 썼다.

## MongoDB에 영화 세 편을 보냈는데 한 편만 저장됐다

[MongoDB 공식 예제](https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field)에서는 영화 한 편이 문서 한 건이다. `insertMany()`로 아래 세 건을 같은 컬렉션(문서 모음)에 한꺼번에 저장하려 한다. 한 컬렉션 안에서는 문서마다 식별자(`_id`)가 달라야 하는데 처음 두 편은 모두 13번이다.

| 입력 순서 | 영화 | `_id` |
|---|---|---:|
| 1 | Inception | 13 |
| 2 | The Dark Knight | 13 |
| 3 | Interstellar | 14 |

**AS-IS** [MongoDB 한국어 매뉴얼의 실행 결과 설명](https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field)

> 하나의 문서 삽입되었다는 점에 유의하세요. `_id: 13` 의 첫 번째 문서 성공적으로 삽입되었지만 두 번째 삽입은 실패했습니다. 이 작업은 대기열에 있는 나머지 문서를 삽입하지 않습니다.

[같은 매뉴얼의 `ordered` 옵션 설명](https://www.mongodb.com/ko-kr/docs/manual/reference/command/insert/#command-fields)

> 선택 사항. `true`인 경우 삽입이 실패하면 나머지 문서를 삽입하지 않고 반환합니다. `false`인 경우 삽입이 실패하면 나머지 문서를 계속 삽입합니다. 기본값은 `true`입니다.

**TO-BE** K-STE

기본 설정(`ordered: true`)에서는 Inception만 저장됩니다. MongoDB는 입력 순서대로 영화를 한 편씩 저장합니다. 먼저 Inception을 13번으로 저장합니다. 이어서 같은 13번으로 The Dark Knight를 저장하려다 중복 키 오류가 납니다.

첫 오류가 나면 MongoDB는 그때까지 저장한 문서를 그대로 두고 작업을 멈춥니다. 그래서 나머지 두 영화가 빠진 이유가 다릅니다. The Dark Knight는 번호가 겹쳐 저장에 실패했습니다. Interstellar는 14번을 쓸 수 있었지만, 두 번째 영화에서 작업이 끝나 MongoDB가 저장을 시도하지 않았습니다.

`ordered: false`로 바꾸면 중복 키 오류가 나도 나머지 문서의 저장을 계속 시도합니다. 이때는 입력 순서를 보장하지 않습니다. 따라서 13번을 쓰는 두 영화 중 어느 쪽이 저장될지는 미리 알 수 없습니다.

**직접 실행한 결과**

MongoDB 8.0.34에서 빈 컬렉션 두 개에 같은 세 편을 넣었다. 두 번 모두 The Dark Knight를 저장할 때 중복 키 오류 `11000`이 났다. `ordered`가 기본값인 `true`일 때는 한 편이 저장됐고, `false`로 바꿨을 때는 두 편이 저장됐다.

| 영화 | 기본값(`true`) | `false` |
|---|---|---|
| Inception | 저장 | 저장 |
| The Dark Knight | 실패 | 실패 |
| Interstellar | 시도 안 함 | 저장 |

[재현 명령](examples/insert-many/README.md) / [실행 기록](examples/insert-many/observed.jsonl) / [MongoDB의 실행 순서 설명](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations)

## Azure Service Bus가 중복 메시지에도 성공 응답을 보낼 때

결제 메시지가 큐(메시지 대기열)에 들어가도 [전송 성공 응답이 앱에 도착하지 않을 수 있다](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection). 이때 앱이 같은 메시지를 다시 보내면 큐에 두 건이 쌓일 수 있다. 중복 감지를 켜면 Service Bus는 앱이 메시지에 붙인 식별자(`MessageId`)로 중복을 가려낸다.

**AS-IS** [Microsoft Learn 한국어판](https://learn.microsoft.com/ko-kr/azure/service-bus-messaging/duplicate-detection#how-it-works)

> 항상 `MessageId` GUID일 수 있지만 식별자를 비즈니스 프로세스에 고정하면 예측 가능한 반복성이 생성되며 이는 중복 검색 기능을 효과적으로 사용하는 데 중요합니다.

**TO-BE** K-STE

같은 결제 메시지를 다시 보낼 때는 처음과 같은 `MessageId`를 씁니다. 예를 들어 주문 번호 `12345.2017`과 메시지 제목 `payment`를 조합해 `12345.2017/payment`를 만듭니다. 앱을 다시 시작해도 주문 번호와 제목을 알면 처음 쓴 ID를 다시 만들 수 있습니다.

분할하지 않은 큐에서 중복 감지를 켜면 Service Bus는 메시지 ID만 비교합니다. Service Bus는 처음 받은 메시지의 ID를 기본 10분 동안 기억합니다. 그동안 같은 ID의 메시지를 다시 받으면 앱에 전송 성공을 알리고 새로 받은 메시지는 버립니다. 그래서 앱이 성공 응답을 받아도 큐에 결제 메시지가 한 건 더 쌓이지 않습니다.

고유 식별자(GUID)를 메시지 ID로 써도 됩니다. 다만 재전송할 때 새 GUID를 만들면 본문이 같아도 Service Bus는 다른 메시지로 봅니다.

[분할한 큐](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection#how-it-works)에서는 메시지 ID와 분할 키(`PartitionKey`)가 모두 같아야 중복으로 본다. [ID 보관 시간](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection#duplicate-detection-window-size)은 설정에 따라 달라진다.

## Azure Cosmos DB에서 재고가 두 번 늘어날 수 있는 이유

앱은 클라이언트 라이브러리(SDK)를 통해 Azure Cosmos DB에 상품 정보 변경을 요청한다. [Microsoft의 자전거 상품 예제](https://learn.microsoft.com/ko-kr/azure/cosmos-db/partial-document-update)에는 가격을 `355.45`로 정하는 연산(`set`)과 재고를 10대 늘리는 연산(`incr`)이 있다. 처음 재고는 15대다.

**AS-IS** [Microsoft Learn 한국어판의 HTTP 408/503 항목](https://learn.microsoft.com/ko-kr/azure/cosmos-db/conceptual-resilient-sdk-applications#timeouts-and-connectivity-related-failures-http-408503)

> 쓰기 작업의 경우 이러한 작업이 idempotent가 아니므로 SDK는 다시 시도하지 않습니다. 응답을 기다리는 동안 시간 초과가 발생하면 요청이 서비스에 도달했는지 알 수 없습니다.

**TO-BE** K-STE

재고를 10대 늘려 달라고 요청한 뒤 응답을 기다리다 시간이 초과됐습니다. 이때 서버가 재고를 늘렸는지는 알 수 없습니다. 요청이 서버에 도착하지 않았을 수도 있고, 서버가 재고를 늘린 뒤 보낸 응답만 늦어졌을 수도 있습니다.

같은 요청을 다시 보내면 첫 요청의 결과에 따라 재고가 달라집니다. 첫 요청이 서버에 도착하지 않았다면 두 번째 요청으로 재고가 15대에서 25대로 늘어납니다. 서버가 이미 재고를 25대로 바꿨다면 두 번째 요청을 처리할 때 10대를 더해 35대가 됩니다.

가격을 `355.45`로 정하는 요청은 한 번 처리해도 두 번 처리해도 가격이 `355.45`입니다. 이렇게 같은 요청을 여러 번 처리해도 한 번 처리했을 때와 결과가 같은 성질을 멱등성이라고 합니다. 재고를 10대 늘리는 요청에는 멱등성이 없습니다. 그래서 응답 시간이 초과돼도 SDK는 기본 설정에서 이런 쓰기 요청을 자동으로 다시 보내지 않습니다.

[Microsoft의 연산 설명](https://learn.microsoft.com/ko-kr/azure/cosmos-db/partial-document-update#supported-operations)에 따라 각 연산을 따로 두 번 실행했을 때의 값을 계산했다. [Java SDK의 기본 설정](https://learn.microsoft.com/en-us/java/api/com.azure.cosmos.nonidempotentwriteretryoptions?view=azure-java-stable)과 [HTTP의 멱등성 정의](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)를 참고했다.

## MongoDB에서 재시도까지 실패해도 일부 문서는 저장될 수 있다

앞의 영화 예제에서는 번호가 겹쳐서 오류가 났다. 이번에는 네트워크 오류로 첫 요청의 결과를 받지 못한 경우를 살펴본다. [재시도 가능한 쓰기](https://www.mongodb.com/ko-kr/docs/manual/core/retryable-writes/)에서는 MongoDB 드라이버가 같은 요청을 다시 보낼 수 있다.

**AS-IS** [MongoDB 한국어 매뉴얼](https://www.mongodb.com/ko-kr/docs/manual/core/retryable-writes/#error-handling)

> MongoDB 6.1부터 재시도 가능한 쓰기의 첫 번째와 두 번째 시도가 모두 단일 쓰기를 수행하지 않고 실패하면 MongoDB는 `NoWritesPerformed` 라벨과 함께 오류를 반환합니다.

**TO-BE** K-STE

`insertMany()`로 여러 문서를 한 번에 저장할 때는 한 건도 저장하지 못한 경우와 일부만 저장한 경우에 모두 오류가 납니다. 그래서 첫 시도와 재시도가 모두 실패했다는 사실만으로는 저장된 문서가 0건인지, 일부는 저장됐는지 알 수 없습니다.

MongoDB 6.1부터는 오류에 붙은 `NoWritesPerformed` 라벨로 두 경우를 구분할 수 있습니다. MongoDB는 두 번을 통틀어 한 건도 저장하지 못했을 때만 이 라벨을 붙입니다. 문서를 일부만 저장한 경우에도 오류가 나지만 이 라벨은 붙지 않습니다.

[버전별 차이와 결과표](https://www.mongodb.com/docs/manual/core/retryable-writes/#error-handling)를 보면 6.1 이전에도 두 번 다 실패하면 오류가 났다. 당시에는 한 건도 쓰지 않은 경우를 구분하는 라벨이 없었다.

## 내 글에 써 보기

스킬을 [설치](#설치)했다면 다음 요청 아래에 다듬을 문단을 붙인다. 번역문이라면 대조할 원문도 함께 넣는다.

```text
이 문단을 K-STE로 다듬어 줘. 기술 용어, 조건, 예외, 수치는 그대로 남겨 줘.
근거가 부족해서 뜻을 확정할 수 없는 부분은 원문을 남기고 물어봐.
```

자료를 바탕으로 새 설명을 쓸 때는 설치 없이도 다음 다섯 줄을 쓸 수 있다. 마지막 두 줄에 독자와 질문, 근거 자료를 넣는다.

```text
자료를 근거로 독자의 질문에 바로 답한다. 질문에 대한 답과 그 이유만 쓴다.
먼저 자료에서 결론을 가르는 사실을 골라 서로 연결한다. 조건이 결과를 어떻게 바꾸는지 독자가 따라갈 수 있게 쓴다. 이때 필요한 용어와 수치, 예외는 남긴다.
자료로 결론을 낼 수 없으면 그 결론을 가르는 빠진 조건만 밝힌다. 가정은 사실과 구분한다.
문장을 하나씩 가려 본다. 그 문장이 없어도 답과 이유, 적용 범위가 같고 요청한 정보가 모두 남으면 뺀다. 뺀 내용과 점검 과정은 쓰지 않는다.
답이 끝나면 멈춘다. 자료에 없는 절차나 별도의 조언, 확인 목록을 덧붙이지 않는다.

독자와 질문 =
자료 =
```

기존 문단을 [다듬을 때](skills/k-ste/references/rewrite.md)는 원문에 있는 사실을 모두 보존한다. [새 설명을 쓸 때](skills/k-ste/references/explain.md)는 독자가 물은 내용과 판단 근거를 남긴다.

## 설치

코딩 에이전트에서는 다음 명령으로 스킬을 설치한다.

```sh
npx skills add HC-kang/K-STE
```

모든 요청에 적용하려면 [기본 짧은판](prompts/system-prompt.md#짧은판)을 에이전트의 상시 지침에 넣는다. 스킬만 설치하면 요청에 따라 에이전트가 스킬을 읽지 않을 수 있다.

| 환경 | 기본 지침 | 재작성과 검수 |
|---|---|---|
| Claude Code | `CLAUDE.md`에 짧은판 | 스킬 |
| Codex, Cursor | `AGENTS.md`에 짧은판 | 스킬 |
| ChatGPT, Claude.ai, Gemini | 개인 지침에 짧은판 | 프로젝트 또는 Gem 지침에 전체판 |
| Slack 봇, API | 시스템 프롬프트에 전체판 | 전체판 |

설치하거나 갱신한 뒤 새 대화에서 `k-ste`의 [본문](skills/k-ste/SKILL.md)과 [참고 자료](skills/k-ste/references/)를 각각 열어 첫 제목을 알려 달라고 한다. Hermes에서 갱신 성공 메시지가 떴지만 `rewrite.md`와 `word-swaps.md`가 빠진 사례가 있었다.

스킬 없이 기술 설명을 자주 쓰면 [기술 설명용 짧은판](prompts/explain-short.md)을 단독으로 쓸 수 있다. [기존 스킬과 함께 시험했을 때](evals/results/it61-install/RESULTS.md)는 기본 짧은판과 기술 설명용 짧은판 모두 16쌍 중 13쌍이 검수를 통과했다.

## 어디까지 검증했나

[새 설명을 쓰는 실험](evals/results/it57-focus/RESULTS.md)에서 세 기준을 모두 지킨 글은 한 줄 지시로 썼을 때 12편 중 5편, 위의 다섯 줄 지침으로 썼을 때 12편 중 11편이었다.

| 검수 기준 | 한 줄 | 다섯 줄 |
|---|---:|---:|
| 필요한 관계 세 가지를 모두 남겼다 | 12/12 | 12/12 |
| 미리 고른 주변 정보 두 가지를 모두 뺐다 | 7/12 | 12/12 |
| 근거 없는 결론을 더하지 않았다 | 8/12 | 11/12 |

한 줄 지시는 “한국어 업무 글은 명확하고 정확하게, 독자가 오해하지 않게 쓴다”였다. 자료 6개에 Claude 두 모델이 각각 답했다. Codex가 작성 모델과 지침을 가린 채 [출력 전문](evals/results/it57-focus/data.json)을 검수했다. 차이는 주로 Haiku에서 났다. 위 비교에 쓴 공식 문서는 이 실험에 쓰지 않았다.

[처음 보는 사례에 원리를 적용하는 시험](evals/results/it58-transfer/RESULTS.md)에서 모델 독자는 한 줄 지시로 쓴 글을 읽고 64문제 중 58개를 맞혔다. 다섯 줄 지침에서는 60개를 맞혔다. 차이가 미리 정한 4개에 못 미쳤다. 사람이 더 정확히 읽거나 시간을 절약했는지는 아직 확인하지 못했다.

- [부분 읽기](evals/reader/exp/X17-partial/README.md)에서는 앞부분이나 소제목만 읽거나 중간을 건너뛰면 어떤 근거가 빠지는지 검사했다.
- [업무 판단 시험](evals/transfer/effort.md)에서는 같은 독자가 두 판을 읽고 판단할 때 정확도와 소요 시간, 다시 읽은 횟수를 비교한다.
- [전체 평가 기록](evals/README.md)에는 시험별 입력과 결과, 한계가 있다.

## 작성과 검수 자료

- [기술 설명 작성 기준](docs/standard.md)에 결론, 근거, 범위와 예외를 점검하는 방법을 정리했다.
- [문장 규칙 K0-K15](skills/k-ste/SKILL.md)가 서로 충돌하면 의미를 보존하는 K0를 우선한다.
- [한국어 표현 사전](skills/k-ste/references/meaning.md)에서 표현에 따라 조건과 범위가 어떻게 달라지는지 비교할 수 있다.
- [용어집 예시](docs/glossary.md)와 [변경 절차](CONTRIBUTING.md)는 팀의 용어와 검수 기준을 정할 때 쓴다.

## 범위와 출처

K-STE는 한국어 업무 글을 대상으로 한다. 홍보 문구와 창작 글은 적용 범위에서 제외한다. K-STE는 독자적으로 작성한 공개 초안이다. 공인 표준이 아니며 ASD-STE100을 번역한 문서도 아니다.

[ASD-STE100 Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=45)의 기술 용어 원칙과 [한국어 정밀 언어 사례](docs/research/2026-10-17-korean-precision-language.md)를 참고했다. [사람 독자 연구](docs/research/2026-11-06-human-reader-evidence.md)와 [기관 보고서 형식](docs/research/2026-11-14-institutional-report-formats.md)도 검토했다. 그 밖에 [SimpleEnglish](https://github.com/AminBlg/SimpleEnglish), [ko-ste](https://github.com/fivestar1103/ko-ste), [ste-ko](https://github.com/beamonic/ste-ko)도 참고했다.

K-STE의 라이선스는 [MIT](LICENSE)다. 인용한 문단은 2026년 12월 14일에 한국어 공식 문서와 대조했다. 각 인용문 위에 원문 링크를 표시했다.
