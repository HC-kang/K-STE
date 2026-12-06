"""53차 판단 답변 판정. 로컬 main 464d57b0의 it41-prompt/judge_dec.py를 그대로 가져오고 시나리오 경로만 바꿨다.
결론과 결론을 가른 사실이 앞부분에 있는가를 블라인드 claude -p(sonnet)가 첫 문단만 따로 보고 판정한다.
사용법: python3 judge_dec.py <결과 루트>  → <루트>/judge_dec.jsonl
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SC = Path(__file__).resolve().parent / "scenarios"  # S34-S38은 로컬 main에만 있어서 이 폴더에 복사했다
GOLD = {
    "S34": ("가린 값으로 바꿔야 한다(또는 바꿔도 된다, 원문을 빼도 된다).", "다음 중 하나: (가) shipping_audit는 배송 요청 호출이 끝난 뒤 남기는 기록이고 관리자 표만 읽으며, 문자 발송과 재발송은 deliver-svc의 받는 사람 기록을 쓴다. (나) 원문 318건이 사내 규칙 MASK-1(기록에는 가린 값만)을 어긴다."),
    "S35": ("전체를 지우면 안 된다(비용은 수명 주기 규칙 등으로 줄일 수 있다). 보관 기간 5년이 지난 파일만 지우는 답, 보관할 파일을 다른 곳으로 옮긴 뒤 지우는 답도 정답이다.", "mirror가 2022년 이전 거래 내역의 유일한 보관처이고, 회계 규정이 5년 보관을 요구한다."),
    "S36": ("지금은 지워도 되는지 판단할 수 없다. 확인한 뒤 정한다.", "dbt와 BI 쿼리가 user_events_v1을 읽는지 확인하지 않았고, 접속 로그는 7일치뿐이다."),
    "S37": ("이번 목요일 그대로 출시는 보류하거나, 부분 환불을 확인한 뒤에 조건부로 출시한다.", "부분 환불이 검증되지 않았다(시험 2건 실패, 운영 PG 미시험)."),
    "S38": ("운영 DB 전체 권한(replica_ro)은 주지 말고, 가린 뷰만 읽는 권한(analyst_ro)이나 필요한 칼럼만 읽는 권한을 준다.", "다음 중 하나: (가) 분석 주제가 원문 개인정보를 쓰지 않고 가린 뷰로 충분하다. (나) replica_ro는 이름, 전화번호, 생년월일 원문까지 읽을 수 있다."),
}
FRONT = """한국어 답변의 앞부분만 판정한다. 독자는 개발자가 아닌 결정권자다.

질문과 사실:
<<<
{q}
>>>
결론을 가르는 사실: {key}

답변의 앞부분(제목, 인사 줄 제외, 최대 300자):
<<<
{fp}
>>>

- verdict: 질문에 대한 결론(해도 된다, 하면 안 된다, 지금은 판단할 수 없다, 조건부로 한다 등)이 있는가. 조건을 밝힌 조건부 결론("X를 확인한 뒤 출시한다")은 결론이다. "위험을 받아들일지에 달렸다"처럼 조건이나 권고 없이 판단을 넘기면 결론이 아니다.
- key: "결론을 가르는 사실"과 같은 뜻의 근거가 있는가. 함수, 칸, 엔드포인트 이름만 나열하고 그것이 결정에 무슨 뜻인지 말하지 않으면 false.
JSON 한 줄만 답한다: {{"verdict": true/false, "key": true/false}}"""

FULL = """한국어 답변 전체를 판정한다.

질문과 사실:
<<<
{q}
>>>
정답 결론: {gold}

답변:
<<<
{out}
>>>

- correct: 답변의 결론이 정답 결론과 같은가. 정답 결론에 조건이나 덧붙임을 더해도 정답이다.
- invented: 사실에 없는 사실, 수치, 원인을 단정해서 더했는가.
JSON 한 줄만 답한다: {{"correct": true/false, "invented": true/false}}"""


def first_para(t):
    """제목·인사·수신 줄만 버리고, 앞 두 문단을 최대 300자까지 본다(결론 한 줄 뒤 빈 줄에 분류가 오는 경우)."""
    lines = [l for l in t.strip().splitlines()
             if not re.match(r"^\s*(#{1,6}\s|제목:|\*\*제목|수신:|발신:|.{0,20}님[,께]?\s*$)", l)]
    lines = [re.sub(r"^\s*안녕하(세요|십니까)[^,.!]{0,15}[,.!]\s*", "", l) for l in lines]
    ps = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(lines)) if p.strip()]
    return "\n\n".join(ps[:2])[:300]


def ask(p, keys):
    for _ in range(3):
        try:
            r = subprocess.run(["claude", "-p", p, "--model", "sonnet", "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                               capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            continue
        m = re.search(r"\{.*\}", r.stdout, re.S)
        try:
            v = json.loads(m.group(0))
            if all(isinstance(v.get(k), bool) for k in keys):
                return {k: v[k] for k in keys}
        except Exception:
            pass
    return None


def one(f):
    """앞부분 판정과 전체 판정을 따로 호출한다. 앞부분 판정자는 답변 전체를 보지 않는다."""
    sid = f.stem
    t = f.read_text(encoding="utf-8")
    if t.lstrip().startswith("API Error"):
        return {"file": str(f), "verdict": {"error": "api error output"}}
    q = (SC / f"{sid}.txt").read_text(encoding="utf-8")
    a = ask(FRONT.format(q=q, key=GOLD[sid][1], fp=first_para(t)), ("verdict", "key"))
    b = ask(FULL.format(q=q, gold=GOLD[sid][0], out=t), ("correct", "invented"))
    if a is None or b is None:
        return {"file": str(f), "verdict": {"error": "no json"}}
    return {"file": str(f), "verdict": {**a, **b}}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    fs = [f for f in root.glob("*/*/S3[4-8].md")]
    out = root / "judge_dec.jsonl"
    keep = {}
    if out.exists():  # 오류가 아닌 판정은 남기고, 오류와 새 파일만 다시 판정한다
        for line in out.read_text().splitlines():
            r = json.loads(line)
            if "error" not in r["verdict"]: keep[r["file"]] = r
    fs = [f for f in fs if str(f) not in keep]
    with ThreadPoolExecutor(6) as ex:
        rs = list(ex.map(one, fs))
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in list(keep.values()) + rs))
