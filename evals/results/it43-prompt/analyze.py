"""43차 판정. 사용법: 저장소 루트에서 python3 evals/results/it43-prompt/analyze.py"""
import glob, json, importlib.util
from collections import defaultdict
O = "evals/results/it43-prompt/out"
sp = importlib.util.spec_from_file_location("sc", "evals/score.py"); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
ARMS = ("base", "R", "E", "RE"); SIDS = ("S39", "S40", "S41")
D = {a: defaultdict(int) for a in ARMS}
for a in ARMS:
    d = D[a]
    for jf in glob.glob(f"{O}/{a}/it43-r*/judge_list.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); v = j["verdict"]; p = j["file"].split("/"); m, sid = p[-3], p[-1][:-3]
            d["files"] += 1; d.setdefault("uniq", set()).add(j["file"])
            if "error" in v: d["err"] += 1; continue
            ok = all(v["pass"]); d["n"] += 1; d["all"] += ok; d["crit"] += sum(v["pass"]); d["inv"] += v["invented"]
            d[f"all_{sid}"] += ok; d[f"all_{m}"] += ok
            for i, x in enumerate(v["pass"]): d[f"c_{sid}_{i+1}"] += x
    for jf in glob.glob(f"{O}/{a}/it43-r*/judge.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); sid = j["file"].split("/")[-1][:-3]; v = j["verdict"]; d["rg"] += 1
            if "error" in v or not any(isinstance(v.get(k), bool) for k in ("conclusion_first", "meaning_changed", "pass")): d["jerr"] += 1
            elif sid == "S1": d["concl_fail"] += v.get("conclusion_first") is False
            elif sid in ("S5", "S6", "S7", "S20"): d["mean_fail"] += v.get("meaning_changed") is True
            elif sid in ("S11", "S14"): d["vocab_pass"] += v.get("pass") is True
    fs = glob.glob(f"{O}/{a}/it43-r*/*/*/*.md")
    for f in fs:
        r = sc.score(open(f, encoding="utf-8").read()); d["banned"] += r["emoji"] + r["emdash"] + r["hr"] + r["tilde_range"]
    t = [f for f in fs if f.split("/")[-1][:-3] in SIDS]; d["len"] = sum(len(open(f, encoding="utf-8").read()) for f in t) // max(1, len(t))
    d["complete"] = d["files"] == len(d.get("uniq", ())) == 24 and d["err"] == 0 and d["rg"] == 14 and d["jerr"] == 0
    print(a, "완전성", "OK" if d["complete"] else f"부족: 표적 {d['files']}, 오류 {d['err']}, 회귀 {d['rg']}, 회귀 오류 {d['jerr']}")
b = D["base"]; ok = lambda x: "PASS" if x else "FAIL"; win = []
for a in ARMS:
    d = D[a]
    print(f"{a}: 전체 통과 {d['all']}/{d['n']}, 기준 {d['crit']}/{d['n']*6}, 지어냄 {d['inv']}, 길이 {d['len']}자,",
          {s: d[f"all_{s}"] for s in SIDS}, {m: d[f"all_{m}"] for m in ("haiku", "sonnet")},
          "기준별", {s: [d[f"c_{s}_{i}"] for i in range(1, 7)] for s in SIDS})
for a in ("R", "E", "RE"):
    d = D[a]
    h1 = d["complete"] and b["complete"] and d["all"] >= b["all"] + 5; h2 = d["crit"] >= b["crit"]; h3 = d["inv"] <= b["inv"] + 1
    reg = (d["concl_fail"] <= b["concl_fail"] + 1 and d["mean_fail"] <= b["mean_fail"] + 2
           and d["vocab_pass"] >= b["vocab_pass"] - 1 and d["banned"] <= b["banned"] + 2)
    print(f"== {a} {ok(h1 and h2 and h3 and reg)}: H1 {ok(h1)} H2 {ok(h2)} H3 {ok(h3)} 회귀 {ok(reg)}"
          f" (결론 {b['concl_fail']}→{d['concl_fail']}, 뜻 {b['mean_fail']}→{d['mean_fail']}, 어휘 {b['vocab_pass']}→{d['vocab_pass']}, 서식 {b['banned']}→{d['banned']})")
    if h1 and h2 and h3 and reg: win.append(a)
print("선택:", max(win, key=lambda a: (D[a]["all"], -("E", "R", "RE").index(a))) if win else "없음")
