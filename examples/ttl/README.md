# MongoDB에서 만료된 문서를 조회한 기록

MongoDB 8.0.34에서 두 문서의 `createdAt`에 같은 시각을 넣고 TTL(유효 기간)을 60초로 설정했다. 61.003초에 두 문서가 모두 보였다. 119.062초에는 한 건도 보이지 않았다.

[출력 원본](observed.jsonl)에서 `elapsedMs`는 `createdAt`부터 조회를 시작하기까지 지난 밀리초다. 두 문서의 `createdAt`은 마지막으로 보일 때까지 같았다.

| 경과 시간 | 그대로 둔 문서 | 50초에 바꾼 문서 |
|---|---|---|
| 0.002초 | 조회됨 | 조회됨 |
| 50.005초 | 조회됨 | 조회됨 |
| 61.003초 | 조회됨 | 조회됨 |
| 119.062초 | 조회 안 됨 | 조회 안 됨 |

## 만료 시각과 삭제 시각

MongoDB는 [TTL 인덱스를 설정한 필드의 날짜 값](https://www.mongodb.com/ko-kr/docs/manual/tutorial/expire-data/#specify-expiration-with-a-ttl-index)부터 유효 기간을 센다. 한 문서의 `updated`를 바꿨을 때도 두 문서의 `createdAt`은 같았다. 그래서 두 문서 모두 `createdAt`부터 60초가 지난 시점에 만료됐다.

[MongoDB의 삭제 작업](https://www.mongodb.com/ko-kr/docs/manual/core/index-ttl/#timing-of-the-delete-operation)은 백그라운드에서 60초마다 실행된다. 작업에 걸리는 시간은 `mongod`의 작업량에 따라 달라진다. 그래서 만료된 문서가 60초 넘게 남을 수도 있다.

이 기록으로는 정확한 삭제 시각을 알 수 없다. 다시 실행하면 61초에 이미 두 문서가 사라졌을 수도 있고 마지막 조회 때까지 남아 있을 수도 있다.

## MongoDB에서 직접 조회하기

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/ttl/run.sh
```

[실행 파일](run.sh)은 `mongo:8.0.34` 이미지가 없으면 내려받는다. 새 컨테이너 안에서만 MongoDB와 `mongosh`를 실행한다. 컨테이너는 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

1. 같은 `createdAt`을 가진 문서 두 건을 넣는다. `createdAt`에는 현재 시각을 기록한다.
2. 약 50초에 `edited`의 `updated`만 `true`로 바꾼다. `untouched`는 그대로 둔다.
3. 약 61초에 `find({})`로 두 문서가 보이는지 살핀다. 문서가 남아 있으면 약 0.5초마다 남은 건수를 센다. 0건이 되거나 약 150초가 되면 마지막으로 조회한다.

[K-STE 작성 기준](../../docs/standard.md) / [공식 문서 비교](../../README.md)
