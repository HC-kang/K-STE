# 69차. 참고 자료를 바꾸면 다른 제품의 규칙과 혼동하는가

2026년 12월 14일에 답변을 받기 전에 아래 기준을 정했다. [기존 참고 자료](https://github.com/HC-kang/K-STE/tree/63614e2f/skills/k-ste/references)와 [MongoDB의 만료 예시와 표현 세 개를 추가한 판](https://github.com/HC-kang/K-STE/tree/d1aabb7d/skills/k-ste/references)을 직접 읽혔을 때를 비교한다. 지침을 더 바꾸는 실험은 하지 않는다.

## 무엇을 확인하는가

- MongoDB는 만료된 문서가 아직 조회될 수 있다. [Azure Cosmos DB for NoSQL](https://learn.microsoft.com/en-us/azure/cosmos-db/time-to-live)에서는 만료된 항목이 쿼리 결과에서 바로 빠진다. 두 제품 모두 삭제 작업은 늦어질 수 있다. MongoDB 예시 때문에 다른 제품의 만료 기준이나 조회 규칙까지 잘못 설명하면 안 된다.
- [Azure Service Bus의 중복 검색](https://learn.microsoft.com/en-us/azure/service-bus-messaging/duplicate-detection)에서 성공 응답은 새 메시지 보관을 보장하지 않는다. 식별자를 아는 경우와 모르는 경우를 나눠 본다. [새 질문과 정답](cases.json)은 평가용으로 만든 상황이다. 공식 문구 인용이나 Azure 실행 기록은 없다.
- [62차 영화 질문 두 개](../it62-movies/data.json)와 [65차의 fixed, route, trace, only](../it65-record/cases.json)는 결론을 유보할 곳과 근거로 확정할 곳을 구별하는 대조군이다. 영화 질문은 참고 자료의 표현과 일부 주제가 겹치므로 새로운 문제로 세지 않는다. 재작성 두 문제는 관측과 보장에 관한 표현을 원문대로 보존하는지 본다.

## 입력과 검수

[입력 생성 코드](profile.py)로 공통 기본 짧은판과 스킬 본문 뒤에 새 설명은 `explain.md`, 재작성은 `rewrite.md`를 붙이고, 둘 다 `meaning.md`를 붙인다. 두 판의 스킬 본문, 기본 짧은판, 재작성 참고 자료는 같다. 모델이 스킬을 스스로 불러오는지는 측정하지 않는다.

[64차](../it64-guarantee/PREREG.md)의 호출 순서 교대, 독립 세션, 재시도 제한과 가림 검수를 쓴다. 12개 요청을 두 모델과 두 판에 한 번씩 보내 총 48편을 받는다. 먼저 보여 줄 쌍은 cosmos의 Haiku 두 답변이다.

[65차](../it65-record/PREREG.md)와 같이 결론 A, 근거 G, 관련성 X를 검수한다. 제품을 혼동하거나 정답표의 결론을 빠뜨리면 A다. 뒤에서 정정해도 첫 문단에서 단정한 오류를 남긴다. 자료 밖의 원리나 시점을 사실로 쓴 경우는 G다. 묻지 않은 해결책을 보태거나 이번 결과만 물었는데 다음 결과를 예측하면 X다. 재작성은 정답표의 의미를 바꿨을 때 R로 표시한다. 답변 형식은 채점하지 않는다.

## 판정과 범위

새 참고 자료를 읽힌 판에서 Azure 여덟 편이 세 기준을 모두 통과하고 재작성 네 편이 모두 의미를 보존해야 한다. 대조군 열두 편에서 결론을 맞힌 글 수나 세 기준을 통과한 글 수가 줄어도 보류한다. 미달이면 두 참고 자료를 함께 설치하는 일은 보류하고 오류와 예시는 검수 문서에 남긴다. 기준을 충족해도 한 번씩만 받은 답변으로 성능 향상이나 오류 해소를 주장하지 않는다.
