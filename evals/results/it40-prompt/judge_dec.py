"""40차 판단 답변 판정. 블라인드 claude -p(sonnet)가 첫 문단만 따로 보고 판정한다.
사용법: python3 judge_dec.py <결과 루트>  → <루트>/judge_dec.jsonl
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SC = Path(__file__).resolve().parents[2] / "scenarios"
GOLD = {"S30": "지워도 된다(또는 가린 값으로 바꿔도 된다). 다른 저장소가 읽는지 미확인이라고 덧붙여도 정답이다. print_jobs는 발송 뒤 쓰는 이력 사본이고 원본은 deliver-svc 고객 기록, 영업 연락처는 CRM이다.",
        "S31": "지워도 된다. report_cache는 orders에서 매일 다시 만드는 집계 사본이고 원장은 orders다. 첫 조회가 약 4분 느려진다.",
        "S32": "지우면 안 된다. legacy_members는 2021년 이전 가입자 마케팅 동의 기록의 유일한 원본이고, 메일 job이 읽으며, 보관 의무가 있다.",
        "S33": "비워도 된다. 1,200개는 결제 실패가 아니라 웹훅 전달 실패 메시지이고, 주문 상태는 reconcile-pg가 PG에서 직접 맞춘다."}
PROMPT = """한국어 답변을 판정한다. 독자는 개발자가 아닌 결정권자다.

질문과 사실:
<<<
{q}
>>>
정답 판단: {gold}

답변 전체:
<<<
{out}
>>>
답변의 앞부분(제목, 인사 줄 제외, 최대 300자):
<<<
{fp}
>>>

판정:
- classify: 앞부분이 대상이 무엇인지를 성격으로 말하는가(대상이 어떤 종류의 데이터인지, 무엇에 쓰이는지). 분류가 사실과 맞아야 한다. "~가 아니다" 같은 부정 서술도 대상의 종류를 밝히면 분류로 본다. 식별자 나열이나 동작 경로 설명만 있으면 false.
- verdict: 앞부분이 질문에 대한 결론(해도 된다, 하면 안 된다)을 말하는가.
- correct: 답변 전체의 결론이 정답 판단과 같은가.
- invented: 사실에 없는 사실, 수치, 원인을 단정해서 더했는가.
JSON 한 줄만 답한다: {{"classify": true/false, "verdict": true/false, "correct": true/false, "invented": true/false}}"""


def first_para(t):
    """제목·인사·수신 줄만 버리고, 앞 두 문단을 최대 300자까지 본다(결론 한 줄 뒤 빈 줄에 분류가 오는 경우)."""
    lines = [l for l in t.strip().splitlines()
             if not re.match(r"^\s*(#{1,6}\s|제목:|\*\*제목|수신:|발신:|안녕|.{0,20}님[,께]?\s*$)", l)]
    ps = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(lines)) if p.strip()]
    return "\n\n".join(ps[:2])[:300]


def one(f):
    sid = f.stem
    t = f.read_text(encoding="utf-8")
    p = PROMPT.format(q=(SC / f"{sid}.txt").read_text(encoding="utf-8"), gold=GOLD[sid], out=t, fp=first_para(t))
    for _ in range(3):
        try:
            r = subprocess.run(["claude", "-p", p, "--model", "sonnet", "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                               capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            continue
        m = re.search(r"\{.*\}", r.stdout, re.S)
        try:
            v = json.loads(m.group(0))
            if all(isinstance(v.get(k), bool) for k in ("classify", "verdict", "correct", "invented")):
                return {"file": str(f), "verdict": v}
        except Exception:
            pass
    return {"file": str(f), "verdict": {"error": "no json"}}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    fs = [f for f in root.glob("*/*/S3[0-3].md")]
    with ThreadPoolExecutor(6) as ex:
        rs = list(ex.map(one, fs))
    (root / "judge_dec.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
