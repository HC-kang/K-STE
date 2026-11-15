"""34차 명사형 서술 계수기. 33차 G4(score.py fragment+nominal)는 K3가 허용하는 이름 나열 목록도 셌다.
이 계수기는 서술어가 명사로 끝난 줄만 센다. 사용자의 우려는 이런 줄에서 시제, 행위자, 사실과 지시의 구분이 사라지는 것이다.
- pred: 목록 항목이나 본문 줄이 서술성 명사(증가, 완료, 확인 필요 등)나 "~함/~됨/~음/~임"으로 끝난다.
  "라벨: 값" 줄은 값이 "~함/~됨/~음/~임"으로 끝날 때만 센다(사용자가 "라벨: 값"을 허용했다).
- missing: "확인 필요"가 들어간 줄. 새 글에서 빠진 정보의 목록을 덧붙이지 않는다(K0).
"""
import re

FENCE = re.compile(r"```.*?```", re.S)
LIST = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADER = re.compile(r"^\s*#{1,6}\s")
BOLD_ONLY = re.compile(r"^\*\*[^*]+\*\*:?$")
LABEL = re.compile(r"^(?:\*\*)?([^:*]{1,20})(?:\*\*)?\s*:(?:\*\*)?\s+(.+)$")
TAIL = re.compile(r"[\s.!。)\]\"'”’`*]+$")
FORM = re.compile(r"(함|됨|음|임|바람)$")
PRED = re.compile(r"(증가|감소|상승|하락|완료|필요|예정|진행 ?중|확인 ?중|조사 ?중|중|발생|변경|적용|반영|처리|조치|대응|확인|중단|요청|검토|배포|롤백|재시작|수정|추가|삭제|설치|실행|교체|이관|복구|파악|미확인|미파악)$")


def last(s):
    return TAIL.sub("", re.sub(r"\([^()]*\)$", "", TAIL.sub("", s)))


def count(text):
    pred = missing = 0
    for raw in FENCE.sub("", text).splitlines():
        line = re.sub(r"^\s*>\s?", "", raw).strip()
        if not line or HEADER.match(line) or BOLD_ONLY.match(line) or line.startswith("|") or line.endswith("?"):
            continue
        missing += "확인 필요" in line
        body = LIST.sub("", line).strip()
        m = LABEL.match(body)
        end = last(m.group(2) if m else body)
        if m:
            pred += bool(FORM.search(end))
        else:
            pred += bool(FORM.search(end) or PRED.search(end))
    return pred, missing


if __name__ == "__main__":
    T = [("- 결제 실패율 0.4% → 3.2%로 증가", (1, 0)), ("- 결제 실패율이 0.4%에서 3.2%로 늘었습니다.", (0, 0)),
         ("- 로컬에 실제로 설치된 `@company/ui` 버전", (0, 0)), ("- `package-lock.json`이 바뀌었는지 여부.", (0, 0)),
         ("- CI 러너의 OS가 Linux인지 확인 필요", (1, 1)), ("**담당자**: 김민수(백엔드)", (0, 0)),
         ("- 로컬 `node_modules`(폴더): 3일 전보다 먼저 설치함", (1, 0)), ("**원인**", (0, 0)),
         ("- 14:05 배포(v2.31.0)와의 관련 여부 확인 중", (1, 0)), ("- 배포 롤백", (1, 0)), ("상태: 확인 중", (0, 0)),
         ("확인 필요: 무엇이 초기화되는지 원문에 없습니다.", (0, 1)), ("- 아직 파악되지 않았습니다.", (0, 0)),
         ("- 원인 미파악", (1, 0)), ("| 500건 | 충족 |", (0, 0)), ("**다음 업데이트**: 15:00", (0, 0))]
    for t, want in T:
        assert count(t) == want, (t, count(t), want)
    print("self-test ok", len(T))
