# TTL이 60초인 알림이 61초에 조회되는 이유

[두 글](../../README.md#ttl이-60초인데-61초에-조회됐다)에서 61초에 보이는 알림 중 MongoDB의 알림은 이미 만료됐다. Azure Cosmos DB for NoSQL의 알림은 110초에 만료된다.

## 0초와 50초 중 언제부터 세나

두 저장소에 0초에 같은 알림을 저장한다. 50초에 두 곳에서 `updated`만 바꾼다. 그 뒤에는 알림을 바꾸지 않는다. 애플리케이션이 만료 시각으로 조회 결과를 거르지 않는다고 가정한다.

| 조건 | MongoDB 일반 컬렉션 | Azure Cosmos DB for NoSQL |
|---|---|---|
| 설정 | `createdAt` 단일 필드 TTL 인덱스 | 컨테이너 기본 TTL 사용 |
| 초 단위 값 | `expireAfterSeconds: 60` | `DefaultTimeToLive = 60`, 항목별 `ttl` 없음 |
| 기준 시각 | `createdAt`의 날짜 값 0초 | 마지막 수정 시각 50초 |
| 만료 시각 | 0 + 60 = 60초 | 50 + 60 = 110초 |
| 61초에 보이는 이유 | 만료됐지만 아직 삭제 전일 수 있다. | 아직 만료되지 않았다. |

- **MongoDB**는 [TTL 인덱스를 설정한 필드의 날짜 값](https://www.mongodb.com/ko-kr/docs/manual/tutorial/expire-data/#specify-expiration-with-a-ttl-index)부터 센다. 이 예에서는 `createdAt`에 날짜 값 하나를 넣었다. `updated`를 바꿀 때 `createdAt`까지 50초로 바꿨다면 만료 시각도 110초로 바뀐다. [백그라운드 삭제](https://www.mongodb.com/ko-kr/docs/manual/core/index-ttl/#delete-operations)가 늦어지면 만료 후 60초가 지나도 데이터가 남을 수 있다.
- **Azure Cosmos DB for NoSQL**에서는 [항목에 별도 TTL이 없으면 컨테이너의 값을 쓴다](https://learn.microsoft.com/ko-kr/azure/cosmos-db/how-to-time-to-live#set-ttl-on-an-item-by-using-the-azure-portal). 이 예처럼 TTL이 양수이면 [마지막으로 수정한 시각부터 센다](https://learn.microsoft.com/ko-kr/azure/cosmos-db/time-to-live). 만료된 항목은 삭제가 끝나기 전에도 쿼리 결과에서 빠진다. Azure 쪽은 공식 문서로 계산했다. Azure에서 직접 조회하지 않았다.

[MongoDB 영문 매뉴얼](https://www.mongodb.com/docs/manual/core/index-ttl/)과 [Microsoft Learn 영문판](https://learn.microsoft.com/en-us/azure/cosmos-db/time-to-live)도 대조했다. 두 저장소의 알림은 가상의 비교 사례다. 아래에서는 MongoDB의 동작만 재현한다.

## MongoDB에서 직접 조회하기

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/ttl/run.sh
```

[실행 파일](run.sh)은 `mongo:8.0.34` 이미지가 없으면 내려받는다. 새 컨테이너 안에서만 MongoDB와 `mongosh`를 실행한다. 컨테이너는 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

1. 같은 `createdAt`을 가진 문서 두 건을 넣는다. `createdAt`에는 현재 시각을 기록한다.
2. 약 50초에 `edited`의 `updated`만 `true`로 바꾼다. `untouched`는 그대로 둔다.
3. 약 61초에 `find({})`로 두 문서가 보이는지 살핀다. 문서가 남아 있으면 약 0.5초마다 남은 건수를 센다. 0건이 되거나 약 150초가 되면 마지막으로 조회한다.

### 한 번 실행한 기록

[출력 원본](observed.jsonl)에서 `elapsedMs`는 `createdAt`부터 조회를 시작하기까지 지난 밀리초다. 두 문서의 `createdAt`은 마지막으로 보일 때까지 같았다.

| 경과 시간 | 그대로 둔 문서 | 50초에 바꾼 문서 |
|---|---|---|
| 0.002초 | 조회됨 | 조회됨 |
| 50.005초 | 조회됨 | 조회됨 |
| 61.003초 | 조회됨 | 조회됨 |
| 119.062초 | 조회 안 됨 | 조회 안 됨 |

두 문서가 정확히 언제 삭제됐는지는 이 기록만으로 알 수 없다. 61초에 이미 한 건도 남지 않을 수 있다. 마지막 조회 때까지 문서가 남을 수도 있다. 60초는 이 예에서 정한 유효 기간이다. 삭제 작업도 기본으로 60초마다 돌지만, 둘을 더한 120초가 삭제 기한이 되지는 않는다.

[30초씩 읽고 수정 시각을 바꿔 보기](../../docs/ttl.html) / [K-STE 작성 기준](../../docs/standard.md)
