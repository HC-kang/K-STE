# MongoDB에서 중복 키 오류가 난 뒤 저장된 영화

MongoDB 8.0.34에서 [매뉴얼의 영화 세 편](https://www.mongodb.com/ko-kr/docs/manual/reference/method/db.collection.insertmany/#insert-several-document-specifying-an-_id-field)을 두 빈 컬렉션에 각각 넣었다. 두 번 모두 The Dark Knight를 저장할 때 중복 키 오류 `11000`이 났지만, 기본 설정에서는 한 편이 남았고 `ordered: false`로 실행했을 때는 두 편이 남았다.

## 입력

두 컬렉션에 같은 순서로 문서를 보냈다. 첫 번째 컬렉션에서는 `ordered`를 지정하지 않아 기본값인 `true`를 썼고, 두 번째 컬렉션에서는 `ordered`만 `false`로 바꿨다.

| 입력 순서 | 영화 | `_id` |
|---|---|---:|
| 1 | Inception | 13 |
| 2 | The Dark Knight | 13 |
| 3 | Interstellar | 14 |

## 실행 결과

각 실행에서 오류를 받은 직후 컬렉션을 조회하고, [실행 기록](observed.jsonl)의 쓰기 오류 목록과 대조했다.

| 영화 | 기본값(`true`) | `false` |
|---|---|---|
| Inception | 저장 | 저장 |
| The Dark Knight | 실패 | 실패 |
| Interstellar | 시도 안 함 | 저장 |

기본 설정에서는 MongoDB가 첫 오류에서 작업을 멈추므로 세 번째 영화인 Interstellar는 쓰기 오류 목록에도, 저장된 문서 목록에도 없다.

`ordered: false`에서는 [입력 순서를 보장하지 않는다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations). 13번을 쓰는 두 영화 중 이번에는 Inception이 저장됐다. 조회한 문서는 읽기 쉽게 `_id`순으로 정렬했으므로 조회 결과에서 저장 순서를 알 수 없다.

이 실험에서는 같은 요청을 다시 보내지 않았다. 재시도 여부나 `NoWritesPerformed` 라벨을 시험한 결과로 해석하면 안 된다.

## 재현

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/insert-many/run.sh
```

[스크립트](run.sh)는 `mongo:8.0.34` 이미지가 없으면 내려받는다. 임시 컨테이너 안에서만 데이터베이스를 실행한다. 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

출력 첫 줄에는 서버 버전과 입력이 나온다. 다음 두 줄에는 설정별로 오류 코드(`code`), 쓰기 오류가 난 영화(`failedTitles`), 저장한 건수(`insertedCount`), 직접 조회한 문서(`stored`)가 나온다.
