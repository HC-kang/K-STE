# 63차. 스킬 소개를 바꾼 뒤의 자동 호출

[스킬 설명](../../../skills/k-ste/SKILL.md)에 한국어 기술 문서와 업무 글을 언제 쓰고 다듬는지 한국어로 적고, 영어로도 `Korean technical writing`을 명시했다. 설명을 바꾼 판이 [미리 정한 조건](PREREG.md)을 통과했다. 작성 규칙과 참고 자료는 바꾸지 않았다.

## Claude Code에서 스킬을 부른 요청 수

| 요청 | 모델 | 기존 설명 | 새 설명 |
|---|---|---:|---:|
| 기술 문서 | Haiku | 1/4 | 2/4 |
| 기술 문서 | Sonnet | 4/4 | 4/4 |
| 업무 글 | Haiku | 4/4 | 4/4 |
| 업무 글 | Sonnet | 3/4 | 4/4 |
| 광고와 소설 | Haiku | 0/2 | 0/2 |
| 광고와 소설 | Sonnet | 0/2 | 0/2 |

- **Haiku**는 두 판 모두 캐시 설명에서 스킬을 불렀다. 새 설명에서는 기술 문서의 조건 누락을 검수할 때도 불렀다. 영화 예제와 MongoDB 설명을 한 문단으로 작성하는 요청에서는 두 판 모두 부르지 않았다.
- **Sonnet**은 새 설명에서 배포 전 백업 조건을 짧게 줄이는 요청에도 스킬을 불렀다. 기존 설명에서 부르던 요청은 두 모델 모두 새 설명에서도 불렀다.

2026년 12월 14일에 Claude Code 2.1.346에서 `claude-haiku-5-5`와 `claude-sonnet-5-5`를 사용했다. [요청 열 개](cases.json)를 모델별로 두 판에 한 번씩 보냈다. 임시 프로젝트에 K-STE 하나를 설치했다. Claude Code의 내장 스킬은 그대로 뒀다. 사용자 설정과 상시 지침을 뺐고 `Skill`과 `Read` 도구만 허용했다.

`Skill`로 `k-ste`를 부른 뒤 같은 호출 ID의 도구 실행이 성공한 요청을 한 건으로 셌다. 요청 하나에서 두 번 불러도 한 건이다. 답변 품질이나 다른 에이전트의 호출률, 재실행 시의 변동은 측정하지 않았다. 직접 부르는 방법은 [설치 안내](../../../README.md#설치)에 있다.

## 카탈로그 검색과 설치본

2026년 12월 14일에 [새 설명을 게시](https://github.com/HC-kang/K-STE/commit/78f668c9246fcca38adee04836ef751a244e454b)하기 전과 게시한 직후를 비교했다. 두 번 모두 [skills.sh 소개](https://www.skills.sh/hc-kang/k-ste/k-ste)에는 12월 6일에 지운 문장이 남아 있었다. 반면 게시한 뒤 빈 프로젝트에 설치한 스킬 본문과 참고 자료 다섯 개는 새 커밋과 일치했다. 설치 시험에서는 사용 통계 전송을 껐다.

| 공개 검색어 | 게시 전 | 게시 직후 |
|---|---:|---:|
| [k-ste](https://skills.sh/api/search?q=k-ste) | 6건 중 1번째 | 6건 중 1번째 |
| [한국어 글쓰기](https://skills.sh/api/search?q=한국어+글쓰기) | 30건 중 13번째 | 30건 중 13번째 |
| [한국어 기술 문서](https://skills.sh/api/search?q=한국어+기술+문서) | 35건에 없음 | 35건에 없음 |
| [korean technical writing](https://skills.sh/api/search?q=korean+technical+writing) | 13건에 없음 | 13건에 없음 |

공개 검색 응답의 `skills` 목록에서 `source`가 `hc-kang/k-ste`인 항목을 찾았다. 게시 직후 Skills CLI 1.11.0의 `npx skills find`에서도 `k-ste`로는 찾을 수 있었고, `한국어 기술 문서`와 `korean technical writing`으로는 찾지 못했다. 새 설명이 카탈로그에 표시된 뒤의 검색 효과는 확인하지 못했다.

## 재현과 복원

첫 명령은 [저장한 호출 기록](traces.json)을 집계한다. 두 번째 명령은 [기준 커밋](https://github.com/HC-kang/K-STE/commit/85a6425d17a9cd5ccaba67532c645f66f8639416)과 후보 설명으로 두 판의 입력을 복원해 기록된 해시와 대조한다. 마지막 명령만 Claude Code를 실행한다. 새 실행은 빈 폴더를 지정한다.

```sh
python3 evals/results/it63-discovery/run.py report
python3 evals/results/it63-discovery/run.py verify
python3 evals/results/it63-discovery/run.py collect --dir /tmp/kste-63-new
```

두 판에 공통으로 쓰는 참고 자료 다섯 개도 기준 커밋에서 읽는다. 이후에 수정한 기술 설명 참고 자료는 이 실험에 들어가지 않는다.

설명을 되돌릴 때는 기준 커밋의 `skills/k-ste/SKILL.md`에서 `description`만 복원하고 [설치한 스킬](../../../docs/install.md)을 갱신한다.
