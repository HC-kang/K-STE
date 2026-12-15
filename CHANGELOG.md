# K-STE 변경 기록

[최신 정식판](https://github.com/HC-kang/K-STE/releases/latest)에서 설치 파일을 받는다. 팀에서 같은 판을 다시 설치하려면 아래에서 버전 번호를 고른다. 채택하지 않은 실험은 [평가 기록](evals/results/NOTES.md)에 남긴다.

## [v0.4.0](https://github.com/HC-kang/K-STE/releases/tag/v0.4.0) (2026-12-15)

K-STE에 처음으로 버전 번호를 붙였다. [기술 설명 작성 기준 초안 0.4](https://github.com/HC-kang/K-STE/blob/v0.4.0/docs/standard.md)와 함께 배포한다. 스킬 본문과 참고 자료 다섯 개는 [버전 도입 직전 공개판](https://github.com/HC-kang/K-STE/tree/25e21ee9/skills/k-ste)과 같다.

### 설치와 갱신

[최신 정식판](https://github.com/HC-kang/K-STE/releases/latest)의 ZIP으로 설치하면 다음에 갱신할 때도 최신 정식판을 받는다. 이전에 저장소 주소로 설치했다면 [설치 안내](https://github.com/HC-kang/K-STE/blob/v0.4.0/docs/install.md)를 따라 같은 범위에 ZIP으로 한 번 다시 설치해야 출처가 바뀐다.

이 버전을 지정하려면 다음 명령을 쓴다.

```sh
npx skills@1.11.0 add HC-kang/K-STE@v0.4.0 --skill k-ste
```

| 파일 | 용도 |
|---|---|
| `k-ste.zip` | 에이전트용 스킬 |
| `short.txt` | 기본 상시 지침 |
| `full.txt` | 전체 지침 |
| `explain-short.txt` | 기술 설명용 지침 |
| `SHA256SUMS` | 네 파일의 SHA-256 해시 |

텍스트 파일에는 복사할 본문만 담았다. [이체 예제](https://github.com/HC-kang/K-STE/blob/v0.4.0/examples/read-committed/README.md)에서 같은 두 계좌를 조회하는 순서에 따라 합이 900 또는 700으로 나오는 이유를 확인할 수 있다.

### 검증 결과와 한계

[91차 비교](https://github.com/HC-kang/K-STE/blob/v0.4.0/evals/results/it91-focusref/RESULTS.md)에서 두 모델이 같은 질문 10개에 각각 답했다. 작성 모델과 판을 가린 뒤 AI 검수자 둘이 따로 읽었다. 검수를 통과한 글은 공개판에서 20편 중 13편, 실험판에서 20편 중 9편이었다. 실험판은 배포에서 제외했다.

조건을 바꾼 문제에서 독자 모델의 첫 선택은 두 판 모두 20건 전부 정답이었다. 글을 검수할 때는 독자가 직접 계산해야 하는 값이 남았는지, 결론이 틀렸거나 근거를 벗어난 주장이 있는지, 묻지 않은 설명을 덧붙였는지도 살폈다. 사람이 판단하는 데 걸린 시간과 다시 읽은 횟수는 아직 측정하지 않았다.
