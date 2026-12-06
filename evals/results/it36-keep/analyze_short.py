"""36차 짧은판 회귀 집계(PREREG-short.md). 사용법: python3 evals/results/it36-keep/analyze_short.py"""
import glob, json, re, sys
from collections import defaultdict
sys.path.insert(0, "evals")
import score as sc

ROOT = "evals/results/it36-keep/out"
def first(text, anchor):  # 29차 analyze.py와 같다. 줄인 문장이 있는 첫 줄.
    L = [l for l in text.strip().split("\n") if l.strip()] or [""]
    for l in L:
        if anchor in l: return l
    return L[0]
drop = {"S7": lambda t: not re.search(r"백업(이|에)? ?실패", first(t, "배포")),
        "S20": lambda t: not re.search(r"정산(이|에)? ?실패", first(t, "내보내"))}
assert drop["S7"]("백업 완료를 확인하고, 실패하면 중단합니다.") and not drop["S7"]("백업이 실패하면 중단합니다.\n")

agg = defaultdict(lambda: defaultdict(int))
for arm in ("cur", "cand2"):
    verdict = {}
    for j in glob.glob(f"{ROOT}/{arm}/it36c-r*/judge.jsonl"):
        run = j.split("/")[-2]
        for line in open(j, encoding="utf-8"):
            row = json.loads(line)
            verdict[f"{run}/{row['file'].split(run + '/')[1]}"] = row["verdict"]
    for f in glob.glob(f"{ROOT}/{arm}/it36c-r*/*/*/S*.md"):
        run, model, cond, name = f.split("/")[-4:]
        sid, t, g = name[:-3], open(f, encoding="utf-8").read(), agg[(arm, cond)]
        g["n"] += 1
        v = verdict.get(f"{run}/{model}/{cond}/{name}")
        if v is None or "meaning_changed" not in v:
            g["unjudged"] += 1
        elif v["meaning_changed"] is True:
            g["G1"] += 1
        if sid in drop and drop[sid](t):
            g["G2"] += 1
        r = sc.score(t)
        g["G3"] += r["preamble"] + r["nominal"] + r["fragment"]
print("| 가지 | 조건 | 출력 | G1 뜻 변경 | G2 주어 탈락 | G3 서두+명사형+조각 | 미판정 |\n|---|---|---:|---:|---:|---:|---:|")
for arm in ("cur", "cand2"):
    for cond in ("short", "agent+short"):
        g = agg[(arm, cond)]
        print(f"| {arm} | {cond} | {g['n']} | {g['G1']} | {g['G2']} | {g['G3']} | {g['unjudged']} |")
