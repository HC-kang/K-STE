# MongoDB에서 중복 키 오류가 난 뒤 저장된 영화

MongoDB 8.0.34에서 [매뉴얼의 영화 세 편](https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field)을 두 빈 컬렉션에 각각 넣었다. 두 실행 모두 같은 중복 키 오류가 났다. 기본 설정에서는 한 편이 남았고, `ordered: false`로 실행했을 때는 두 편이 남았다.

## 재현

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/insert-many/run.sh
```

[스크립트](run.sh)는 `mongo:8.0.34` 이미지가 없으면 내려받는다. 임시 컨테이너 안에서만 데이터베이스를 실행한다. 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

스크립트는 컬렉션마다 같은 문서 세 건을 같은 순서로 전달한다. 첫 번째 컬렉션에서는 매뉴얼의 예제처럼 `ordered`를 지정하지 않는다. 이때 기본값은 `true`다. 두 번째 컬렉션에서는 `ordered`만 `false`로 바꾼다. 스크립트는 각 실행에서 오류를 받은 직후에 그 컬렉션을 조회한다.

## 출력 해석

[실행 기록](observed.jsonl)의 첫 줄에는 서버 버전과 입력을 기록했다. 다음 두 줄에는 설정별로 오류 코드(`code`), 쓰기 오류가 난 영화(`failedTitles`), 저장한 건수(`insertedCount`), 직접 조회한 문서(`stored`)를 기록했다.

| 설정 | 오류 코드 | 오류가 난 영화 | 저장한 건수 | 조회한 영화 |
|---|---|---|---:|---|
| 기본값 | `11000` | The Dark Knight | 1 | Inception |
| `ordered: false` | `11000` | The Dark Knight | 2 | Inception, Interstellar |

두 실행에서 Inception과 The Dark Knight의 `_id`는 모두 13이었다. 기본 설정에서는 첫 오류에서 멈춘다. 그래서 세 번째 영화인 Interstellar는 쓰기 오류 목록에도, 저장된 문서 목록에도 없다.

`ordered: false`에서는 [입력 순서를 보장하지 않는다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations). 13번을 쓰는 두 영화 중 이번에는 Inception이 저장됐다. 조회한 문서는 읽기 쉽게 `_id`순으로 정렬했다. 이 순서로 MongoDB가 어떤 영화를 먼저 저장했는지 판단할 수 없다.

이 실험에서는 같은 요청을 다시 보내지 않았다. 재시도 여부나 `NoWritesPerformed` 라벨을 시험한 결과로 해석하면 안 된다.
