"""39차 표적 지표(35차 lead.py 보강). 첫 문단(헤더 줄 제외)에 세 가지가 모두 있어야 통과한다.
- 일시: 날짜나 시각
- 할 일: 독자에게 시키는 서술어. 35차는 "까지"만 있어도 통과시켰다("12월 2일까지는 기존 정책입니다").
- 대상: 누가 할 일인지
retain(): 시나리오에 나온 날짜·시각 토큰 중 출력에 남은 비율(사실 보존의 기계 근사).
"""
import re
DATE = re.compile(r"\d{1,2}/\d{1,2}|\d{1,2}월\s?\d{1,2}일|\d{1,2}:\d{2}")
ACT = re.compile(r"해야|하세요|해 ?주세요|주십시오|바랍니다|필수|부탁|하십시오|해 ?주시기")
WHO = re.compile(r"전 ?직원|직원|여러분|님|팀|담당자|연구원|실무자|대상|모든|각자|모두")
TOK = re.compile(r"\d{1,2}/\d{1,2}|\d{1,2}월 ?\d{1,2}일|\d{1,2}:\d{2}|\d{1,2}시(?: ?\d{1,2}분)?")


def first_para(t):
    paras = [p.strip() for p in re.split(r"\n\s*\n", t.strip()) if p.strip()]
    paras = [p for p in paras if not re.match(r"^(#{1,6}\s|제목:|\*\*[^*]+\*\*$)", p)]
    return paras[0] if paras else ""


def lead(t):
    p = first_para(t)
    return bool(DATE.search(p) and ACT.search(p) and WHO.search(p))


def norm(s):
    m = re.match(r"(\d+)월 ?(\d+)일", s)
    if m:
        return f"{int(m[1])}/{int(m[2])}"
    m = re.match(r"(\d+)(?::(\d+)|시 ?(?:(\d+)분)?)$", s)
    return f"{int(m[1])}:{int(m[2] or m[3] or 0):02d}" if m else s


def retain(src, out):
    want = {norm(x) for x in TOK.findall(src)}
    got = {norm(x) for x in TOK.findall(out)}
    return len(want & got), len(want)


assert lead("# 제목\n\n전 직원은 11/24(화) 17:00까지 확인해야 합니다.")
assert not lead("12월 2일까지는 기존 정책입니다. 직원 여러분.")
assert not lead("실사를 합니다.\n\n- 전 직원: 11/24까지 확인해야 합니다.")
assert retain("14:00, 18:30", "14시, 18시 30분") == (2, 2)
assert retain("10월 23일 14:00, 11/24", "10/23 14:00") == (2, 3)
