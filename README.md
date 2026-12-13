# K-STE

K-STE는 한국어 기술 문서 작성 기준이다. 복잡한 개념을 설명할 때 독자의 판단에 필요한 조건과 근거를 남기고, 불필요한 개념을 덜어 낸다.

[내 글에 써 보기](#내-글에-써-보기) / [설치](#설치) / [작성 기준](docs/standard.md) / [검증 결과](#어디까지-검증했나)

## Azure Service Bus에서 메시지를 다시 보낼 때

**AS-IS** [Microsoft Learn 한국어판](https://learn.microsoft.com/ko-kr/azure/service-bus-messaging/duplicate-detection#how-it-works)

> 항상 `MessageId` GUID일 수 있지만 식별자를 비즈니스 프로세스에 고정하면 예측 가능한 반복성이 생성되며 이는 중복 검색 기능을 효과적으로 사용하는 데 중요합니다.

**TO-BE** K-STE

> 중복을 가려내려면 메시지를 다시 보낼 때 처음과 같은 `MessageId`를 쓰는 것이 중요합니다. `MessageId`에는 GUID를 써도 됩니다. 업무 정보로 `MessageId`를 정하면 같은 값을 다시 만들 수 있습니다.

[Microsoft의 예](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection#how-it-works)에서는 주문 번호와 메시지 제목을 조합해 `12345.2017/payment`를 만든다.

## MongoDB에서 재시도까지 실패했을 때

**AS-IS** [MongoDB 한국어 매뉴얼](https://www.mongodb.com/ko-kr/docs/manual/core/retryable-writes/#error-handling)

> MongoDB 6.1부터 재시도 가능한 쓰기의 첫 번째와 두 번째 시도가 모두 단일 쓰기를 수행하지 않고 실패하면 MongoDB는 `NoWritesPerformed` 라벨과 함께 오류를 반환합니다.

**TO-BE** K-STE

> 재시도 가능한 쓰기에서 첫 시도와 재시도가 모두 실패하면 MongoDB는 오류를 반환합니다. MongoDB 6.1부터는 두 번을 통틀어 한 건도 쓰지 않았다면 이 오류에 `NoWritesPerformed` 라벨을 붙입니다.

문서를 일부만 저장해도 오류가 난다. [같은 절의 `insertMany()` 결과표](https://www.mongodb.com/docs/manual/core/retryable-writes/#error-handling)에서 두 오류를 구분하는 기준은 라벨이다.

| MongoDB 6.1 이상에서 저장한 문서 | 반환값 | `NoWritesPerformed` 라벨 |
|---|---|---|
| 0건 | 오류 | 있음 |
| 1건 이상, 전체 미만 | 오류 | 없음 |
| 전체 | 성공 | 해당 없음 |

## Azure Cosmos DB에서 쓰기 요청 시간이 초과됐을 때

**AS-IS** [Microsoft Learn 한국어판의 HTTP 408/503 항목](https://learn.microsoft.com/ko-kr/azure/cosmos-db/conceptual-resilient-sdk-applications#timeouts-and-connectivity-related-failures-http-408503)

> 쓰기 작업의 경우 이러한 작업이 idempotent가 아니므로 SDK는 다시 시도하지 않습니다. 응답을 기다리는 동안 시간 초과가 발생하면 요청이 서비스에 도달했는지 알 수 없습니다.

**TO-BE** K-STE

> 응답을 기다리다 시간이 초과되면 쓰기 요청이 서비스에 도착했는지 알 수 없습니다. 같은 요청을 두 번 보내면 한 번 보냈을 때와 결과가 달라질 수 있습니다. SDK는 이처럼 멱등성이 없는 쓰기 요청을 자동으로 다시 보내지 않습니다.

[Microsoft의 예](https://learn.microsoft.com/en-us/azure/cosmos-db/conceptual-resilient-sdk-applications#timeouts-and-connectivity-related-failures-http-408503)에서는 항목 생성 요청을 다시 보낸다. 첫 요청이 서비스에 도착했다면 두 번째 요청에서 HTTP 409(충돌)가 발생할 수 있다.

AS-IS에는 2026년 12월 13일에 확인한 한국어 공식 문서의 문단이나 목록 항목을 통째로 옮겼다. TO-BE는 같은 절의 문맥과 영문판을 대조해 K-STE로 다시 쓴 글이다.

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

한 줄 지시는 “한국어 업무 글은 명확하고 정확하게, 독자가 오해하지 않게 쓴다”였다. 자료 6개에 Claude 두 모델이 각각 답했다. Codex가 작성 모델과 지침을 가린 채 [출력 전문](evals/results/it57-focus/data.json)을 검수했다. 차이는 주로 Haiku에서 났다. 위 공식 문서 세 건은 이 실험에 쓰지 않았다.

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

K-STE의 라이선스는 [MIT](LICENSE)다. 공식 문서에서 인용한 문단에는 각각 출처를 표시했다.
