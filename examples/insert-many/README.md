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

## 같은 입력, 두 가지 결과

빈 컬렉션에 같은 세 편만 넣는다. 다른 작업이 컬렉션을 바꾸지 않고 중복 키 외에 다른 오류가 없다고 하자. 기본 설정에서는 입력 순서대로 저장하므로 Inception만 남는다. `ordered: false`에서는 두 편이 남지만, 두 편의 제목까지 매번 같다고 할 수는 없다.

`ordered: false`의 실행 기록과 같은 규칙으로 가능한 다른 경우를 비교한다. 앱이 보낸 순서는 그대로 두고, The Dark Knight가 13번을 먼저 쓴다고 가정했다.

| 구분 | 이번 기록 | 다른 경우 |
|:---:|---|---|
| `_id` 13 | Inception | The Dark Knight |
| `_id` 14 | Interstellar | Interstellar |
| 실패 | The Dark Knight | Inception |
| 편수 | 두 편 | 두 편 |

‘다른 경우’는 [MongoDB가 저장 순서를 바꿀 수 있다](https://www.mongodb.com/docs/manual/reference/method/db.collection.insertmany/#execution-of-operations)는 규칙을 적용한 예다. The Dark Knight가 13번을 먼저 쓰면 Inception을 저장할 때 중복 키 오류가 난다. 오류가 나도 MongoDB는 나머지 문서의 저장을 계속 시도한다. 14번을 쓰는 영화는 Interstellar뿐이므로 어느 경우든 Interstellar는 남는다.

실제로 관측한 결과는 ‘이번 기록’ 열에만 적었다. 두 경우가 같은 빈도로 일어난다는 근거도 없다.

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

기본 설정은 입력 순서만 검사한다. `ordered: false`는 세 편을 한 편씩 시도하는 순서 여섯 가지를 대입한다. 어느 순서로 시도해도 영화 두 편이 저장되고 그중 한 편은 Interstellar다. 이 중 [실행 기록](observed.jsonl)과 일치하는 세 가지 순서만 살펴보면 14번을 저장한 시점이 오류 전인 경우와 오류 후인 경우가 모두 있다.

이 계산은 중복 키 규칙으로 어디까지 설명할 수 있는지 보여 준다. 특정 서버가 여섯 가지 순서를 실제로 모두 쓰는지, 다음에는 어느 순서를 선택할지 예측하지 않는다. 직접 얻은 같은 형식의 기록을 대조하려면 명령 끝에 파일 경로를 붙인다.

## 재현

Docker가 실행 중이면 저장소 루트에서 다음 명령을 실행한다.

```sh
sh examples/insert-many/run.sh
```

[스크립트](run.sh)는 `mongo:8.0.34` 이미지가 없으면 내려받는다. 임시 컨테이너 안에서만 데이터베이스를 실행한다. 외부 네트워크, 호스트 포트, 기존 데이터 디렉터리를 쓰지 않는다. 스크립트가 끝나면 컨테이너와 임시 데이터가 사라진다.

출력 첫 줄에는 서버 버전과 입력이 나온다. 다음 두 줄에는 설정별로 오류 코드(`code`), 쓰기 오류가 난 영화(`failedTitles`), 저장한 건수(`insertedCount`), 직접 조회한 문서(`stored`)가 나온다.
