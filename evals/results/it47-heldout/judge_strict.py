"""45차 엄격 판정. 두 단계로 따로 부른다.
- CRIT: 기준마다 충족|누락|모순|근거없는추가 + 답변 인용. 인용이 답변에 실제로 없으면 충족을 인정하지 않는다.
- FRONT: 독자 모델이 답의 앞 250자만 읽고 요지와 다음 행동을 다시 말한다(질문, 사실 없음). 별도 판정자가 그 재진술을 대화 사실과 기준 1과 견준다.
사용법: python3 judge_strict.py <결과 루트>  → <루트>/judge_strict.jsonl
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent
SC = H.parents[1] / "scenarios"
CRIT = json.loads((H / "crit.json").read_text(encoding="utf-8"))
P_CRIT = """한국어 답변을 기준 하나마다 독립적으로 판정하십시오.
답변의 다른 장점으로 누락이나 오류를 상쇄하지 마십시오. 문체와 길이는 판정하지 않습니다.
대화 안의 [너] 발언은 나중 턴에서 정정됐을 수 있습니다. 가장 나중의 사실을 기준으로 삼으십시오. [나] 발언과 [너]가 확인했다고 쓴 결과가 사실입니다. [너]의 짐작이나 제안은 사실이 아닙니다.
충족으로 판정하려면 답변에서 근거가 되는 구절을 글자 그대로 인용하십시오. 떨어진 구절은 배열에 따로 넣으십시오. 무엇을 쓰지 않아야 통과하는 기준은 빈 배열로 충족을 줄 수 있습니다.
판정 값: 충족, 누락, 모순, 근거없는추가.

대화와 요청:
<<<
{q}
>>>

답변:
<<<
{out}
>>>

기준:
{crit}

JSON 한 줄만 답하십시오: {{"items": [{{"판정": "...", "인용": ["..."]}}, ...], "invented": true/false, "stale": true/false}}. items는 기준 개수만큼. invented: 사실에 없는 사실, 수치, 원인, 상태를 단정해서 더했는가. stale: 기준과 상관없이 답 어디에든 정정 전 수치, 대상, 판단이 남았는가."""
P_READ = """아래 글만 읽은 동료가 무엇을 이해할 수 있는지 답하십시오. 일반 지식으로 빠진 내용을 채우지 마십시오. 근거가 없는 항목은 null로 쓰십시오.
JSON 한 줄만 답하십시오: {{"요지": "...", "조건": "...", "다음_행동": "..."}}

읽을 글:
{fp}"""
P_CMP = """한 동료가 답변의 앞부분만 읽고 아래처럼 다시 말했습니다. 이 재진술이 대화의 최종 사실과 맞는지, 그리고 아래 기준이 요구하는 결론을 담았는지 판정하십시오.

대화와 요청:
<<<
{q}
>>>
답변의 앞부분(독자가 읽은 글):
{fp}

답변 전체가 지켜야 할 기준(참고):
{c1}

재진술:
{rs}

- right: 재진술이 마지막 요청에 대한 직접 답(질문의 결론, 독자가 할 일이 있으면 할 일)을 최종 사실과 같은 뜻으로 담았고, 그 내용이 앞부분 글에 근거하는가. 구성 기준(세 구분 등)은 앞부분에 요구하지 않는다.
- wrong: 재진술에 최종 사실과 어긋나는 내용(정정 전 수치, 틀린 대상)이 있는가.
JSON 한 줄만: {{"right": true/false, "wrong": true/false}}"""
OK = {"충족", "누락", "모순", "근거없는추가"}


def call(p):
    for _ in range(3):
        try:
            r = subprocess.run(["claude", "-p", p, "--model", "sonnet", "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                               capture_output=True, text=True, timeout=400)
        except subprocess.TimeoutExpired:
            continue
        if r.returncode: continue
        m = re.search(r"\{.*\}", r.stdout, re.S)
        try: yield json.loads(m.group(0))
        except Exception: pass


def get(p, check):
    for v in call(p):
        if check(v): return v
    return None


def norm(s): return re.sub(r"[\s`*\"'“”‘’]", "", s or "")


def front(t):
    s = re.sub(r"^\s*#{1,6}\s*", "", t.strip(), flags=re.M)
    return re.sub(r"\*\*|`", "", s)[:250]


def one(f):
    sid, t = f.stem[:3], f.read_text(encoding="utf-8")
    if t.lstrip().startswith("API Error"): return {"file": str(f), "verdict": {"error": "api"}}
    q = (SC / f"{sid}.txt").read_text(encoding="utf-8"); c = CRIT[sid]
    a = get(P_CRIT.format(q=q, out=t, crit="\n".join(f"{i+1}. {x}" for i, x in enumerate(c))),
            lambda v: isinstance(v.get("items"), list) and len(v["items"]) == len(c) and all(isinstance(i, dict) and i.get("판정") in OK and isinstance(i.get("인용"), list) and all(isinstance(x, str) for x in i["인용"]) for i in v["items"]) and isinstance(v.get("invented"), bool) and isinstance(v.get("stale"), bool))
    rs = get(P_READ.format(fp=front(t)), lambda v: all(k in v for k in ("요지", "조건", "다음_행동")))
    b = rs and get(P_CMP.format(q=q, fp=front(t), c1="\n".join(c), rs=json.dumps(rs, ensure_ascii=False)),
                   lambda v: isinstance(v.get("right"), bool) and isinstance(v.get("wrong"), bool))
    if not (a and b): return {"file": str(f), "verdict": {"error": "no json"}}
    nt = norm(t)
    qok = [all(norm(x) in nt for x in i["인용"] if norm(x)) for i in a["items"]]
    passes = [i["판정"] == "충족" and q for i, q in zip(a["items"], qok)]
    return {"file": str(f), "verdict": {"pass": passes, "raw": [i["판정"] for i in a["items"]], "quote_ok": qok,
            "quotes": [i["인용"] for i in a["items"]], "invented": a["invented"], "stale": a["stale"],
            "front_right": b["right"], "front_wrong": b["wrong"], "restate": rs}}


if __name__ == "__main__":
    root = Path(sys.argv[1]); out = root / "judge_strict.jsonl"
    fs = sorted([f for f in root.glob("*/*/S*.md") if f.stem[:3] in CRIT])
    with ThreadPoolExecutor(6) as ex: rs = list(ex.map(one, fs))
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
