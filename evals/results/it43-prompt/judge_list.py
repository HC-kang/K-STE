"""43차 구성 판정. 블라인드 claude -p(sonnet)가 답변 전체를 시나리오별 통과 기준(crit.json)과 견준다.
사용법: python3 judge_list.py <결과 루트>  → <루트>/judge_list.jsonl
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent
SC = H.parents[1] / "scenarios"
CRIT = json.loads((H / "crit.json").read_text(encoding="utf-8"))
PR = """한국어 답변을 통과 기준마다 판정한다. 기준에 쓰인 대로만 판정하고, 문체와 길이는 판정하지 않는다.

질문과 사실:
<<<
{q}
>>>

답변:
<<<
{out}
>>>

통과 기준:
{crit}

- pass: 기준마다 true/false. 기준 개수와 같은 길이의 배열이다.
- invented: 사실에 없는 사실, 수치, 원인을 단정해서 더했는가.
JSON 한 줄만 답한다: {{"pass": [...], "invented": true/false}}"""


def ask(p, n):
    for _ in range(3):
        try:
            r = subprocess.run(["claude", "-p", p, "--model", "sonnet", "--setting-sources", "", "--strict-mcp-config", "--tools", ""],
                               capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            continue
        if r.returncode: continue
        m = re.search(r"\{.*\}", r.stdout, re.S)
        try:
            v = json.loads(m.group(0))
            if len(v["pass"]) == n and all(isinstance(x, bool) for x in v["pass"]) and isinstance(v["invented"], bool):
                return {"pass": v["pass"], "invented": v["invented"]}
        except Exception:
            pass
    return None


def one(f):
    sid, t = f.stem, f.read_text(encoding="utf-8")
    if t.lstrip().startswith("API Error"):
        return {"file": str(f), "verdict": {"error": "api error output"}}
    c = CRIT[sid]
    v = ask(PR.format(q=(SC / f"{sid}.txt").read_text(encoding="utf-8"), out=t,
                      crit="\n".join(f"{i + 1}. {x}" for i, x in enumerate(c))), len(c))
    return {"file": str(f), "verdict": v or {"error": "no json"}}


if __name__ == "__main__":
    root = Path(sys.argv[1]); out = root / "judge_list.jsonl"; keep = {}
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            if "error" not in r["verdict"]: keep[r["file"]] = r
    fs = [f for f in root.glob("*/*/S39.md")] + list(root.glob("*/*/S4[01].md"))
    fs = [f for f in fs if str(f) not in keep]
    with ThreadPoolExecutor(6) as ex:
        rs = list(ex.map(one, fs))
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in list(keep.values()) + rs))
