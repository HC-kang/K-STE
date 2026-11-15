"""35차 표적 지표: 첫 문단(헤더 줄 제외)에 기한이나 일시와 독자의 할 일이 함께 있는가, 첫 일시가 몇 번째 글자에 나오는가."""
import re
DATE = re.compile(r"\d{1,2}/\d{1,2}|\d{1,2}월\s?\d{1,2}일|\d{1,2}:\d{2}")
DUTY = re.compile(r"해야|하세요|주세요|바랍니다|필수|까지")


def first_para(t):
    paras = [p.strip() for p in re.split(r"\n\s*\n", t.strip()) if p.strip()]
    paras = [p for p in paras if not re.match(r"^(#{1,6}\s|제목:|\*\*[^*]+\*\*$)", p)]
    return paras[0] if paras else ""


def lead(t):
    p = first_para(t)
    m = DATE.search(t)
    return bool(DATE.search(p) and DUTY.search(p)), (m.start() if m else len(t))


assert lead("# 제목\n\n11/24(화) 17:00까지 확인해야 합니다. 목적은 X입니다.")[0]
assert not lead("실사를 합니다. 목적은 불일치 해소입니다.\n\n- 기한: 11/24(화) 17:00까지 확인해야 합니다.")[0]
