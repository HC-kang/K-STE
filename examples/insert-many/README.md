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

## 같은 입력이면 같은 영화가 남을까?

빈 컬렉션에 같은 세 편을 보내고 중복 키 외에 다른 오류가 없다고 하자. 기본 설정에서는 입력 순서대로 저장하므로 Inception만 남는다. `ordered: false`에서는 두 편이 남지만, 두 편의 제목까지 매번 같다고 할 수는 없다.

13번을 먼저 쓰는 영화가 바뀌면 무엇이 달라지는지 보자. 아래 두 경우 모두 앱이 MongoDB에 보낸 순서는 같다.

| `ordered: false` | 13번으로 저장 | 13번 중복 오류 | 14번으로 저장 |
|---|---|---|---|
| 실행 기록 | Inception | The Dark Knight | Interstellar |
| 규칙이 허용하는 다른 경우 | The Dark Knight | Inception | Interstellar |

두 번째 행은 [MongoDB가 저장 순서를 바꿀 수 있다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations)는 규칙을 적용한 예다. The Dark Knight가 13번을 먼저 쓰면 Inception을 저장할 때 중복 키 오류가 난다. Interstellar만 14번을 쓰고 오류가 나도 나머지 영화를 계속 시도하므로 어느 경우든 Interstellar는 남는다.

두 번째 행은 실행 기록에 없다. 두 경우가 같은 빈도로 일어난다는 근거도 없다.

### Interstellar를 오류 뒤에 저장했을까?

실행 기록만으로는 알 수 없다. 다음 두 순서를 가정하면 어느 쪽이든 Inception과 Interstellar가 남고 The Dark Knight에서 오류가 난다.

1. Inception을 저장하고 The Dark Knight에서 오류가 난 뒤 Interstellar를 저장한다.
2. Interstellar를 먼저 저장하고 Inception을 저장한 뒤 The Dark Knight에서 오류가 난다.

“오류가 나도 남은 문서의 저장을 계속 시도한다”는 설정의 동작을 설명한다. “오류가 난 뒤 Interstellar를 저장했다”는 이번 실행의 순서까지 특정한다. 조회 결과와 오류 목록으로는 두 순서를 구별할 수 없다.

### 규칙과 기록 대조하기

저장소 루트에서 다음 명령을 실행하면 [검사 코드](check.py)가 입력 순서와 저장 시도 순서를 구분해 두 설정의 결과를 계산한다. Docker나 MongoDB를 실행할 필요가 없다.

```sh
python3 examples/insert-many/check.py
```

기본 설정은 입력 순서만 검사한다. `ordered: false`는 세 편을 한 편씩 시도하는 순서 여섯 가지를 대입하고, 영화별 결과가 같은 경우를 묶는다. 이 계산으로 특정 서버가 실제로 어느 순서를 선택할지는 알 수 없다.

## 재현

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/insert-many/run.sh
```

[스크립트](run.sh)는 `mongo:8.0.34` 이미지가 없으면 내려받는다. 임시 컨테이너 안에서만 데이터베이스를 실행한다. 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

출력 첫 줄에는 서버 버전과 입력이 나온다. 다음 두 줄에는 설정별로 오류 코드(`code`), 쓰기 오류가 난 영화(`failedTitles`), 저장한 건수(`insertedCount`), 직접 조회한 문서(`stored`)가 나온다.
