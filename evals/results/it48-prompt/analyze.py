"""48차 판정. 사용법: 저장소 루트에서 python3 evals/results/it48-prompt/analyze.py"""
import glob, json, importlib.util
from collections import defaultdict
O = "evals/results/it48-prompt/out"; ARMS = ("cur", "A", "B"); SIDS = ("S49", "S50", "S51", "S52", "S53", "S54")
sp = importlib.util.spec_from_file_location("sc", "evals/score.py"); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
D = {a: defaultdict(int) for a in ARMS}
for a in ARMS:
    d = D[a]; seen = set(); inv = {}
    for tr in glob.glob(f"{O}/{a}/it48-r*/*/agent+short/trace.txt"):
        for l in open(tr, encoding="utf-8"):
            sid, sk = l.split("\t")[:2]; inv[tr.rsplit("/", 1)[0] + "/" + sid + ".md"] = "k-ste" in sk
    for jf in glob.glob(f"{O}/{a}/it48-r*/judge_strict.jsonl"):
        for l in open(jf, encoding="utf-8"):
            j = json.loads(l); v = j["verdict"]; f = j["file"]; sid = f.split("/")[-1][:3]; m = f.split("/")[-3]; seen.add(f); d["files"] += 1
            if "error" in v: d["err"] += 1; continue
            ok = all(v["pass"]); d["n"] += 1; d["all"] += ok; d["crit"] += sum(v["pass"]); d["stale"] += v["stale"]; d["inv"] += v["invented"]; d["front"] += v["front_right"]
            d[f"all_{sid}"] += ok; d[f"all_{m}"] += ok
            sk = inv.get(f.split("/evals/results/")[-1], None)
            for i, x in enumerate(v["pass"]): d[f"c_{sid}_{i+1}"] += x
    for jf in glob.glob(f"{O}/{a}/it48-r*/judge.jsonl"):
        for l in open(jf, encoding="utf-8"):
            j = json.loads(l); sid = j["file"].split("/")[-1][:-3]; v = j["verdict"]; d["rg"] += 1
            if "error" in v or not any(isinstance(v.get(k), bool) for k in ("conclusion_first", "meaning_changed", "pass")): d["jerr"] += 1
            elif sid == "S1": d["concl_fail"] += v.get("conclusion_first") is False
            elif sid in ("S5", "S6", "S7", "S20"): d["mean_fail"] += v.get("meaning_changed") is True
            elif sid in ("S11", "S14"): d["vocab_pass"] += v.get("pass") is True
    fs = glob.glob(f"{O}/{a}/it48-r*/*/*/*.md")
    for f in fs:
        r = sc.score(open(f, encoding="utf-8").read()); d["banned"] += r["emoji"] + r["emdash"] + r["hr"] + r["tilde_range"]
    t = [f for f in fs if f.split("/")[-1][:-3] in SIDS]; d["len"] = sum(len(open(f, encoding="utf-8").read()) for f in t) // max(1, len(t))
    hk = [l.split("\t")[1] for tr in glob.glob(f"{O}/{a}/it48-r*/haiku/agent+short/trace.txt") for l in open(tr) if l.split("\t")[0] in SIDS]
    d["hk"] = sum("k-ste" in x for x in hk); d["hn"] = len(hk)
    d["complete"] = d["files"] == len(seen) == 48 and d["err"] == 0 and d["rg"] == 14 and d["jerr"] == 0
    print(a, "완전성", "OK" if d["complete"] else f"부족: 표적 {d['files']}(고유 {len(seen)}), 오류 {d['err']}, 회귀 {d['rg']}, 회귀 오류 {d['jerr']}")
c = D["cur"]; ok = lambda x: "PASS" if x else "FAIL"
for a in ARMS:
    d = D[a]
    print(f"{a}: 전체 통과 {d['all']}/{d['n']}, 기준 {d['crit']}/{d['n']*6}, 정정전 {d['stale']}, 지어냄 {d['inv']}, 앞부분 {d['front']}, 길이 {d['len']}자, haiku 호출 {d['hk']}/{d['hn']},",
          {s: d[f"all_{s}"] for s in SIDS}, {m: d[f"all_{m}"] for m in ("haiku", "sonnet")},
          "기준별", {s: [d[f"c_{s}_{i}"] for i in range(1, 7)] for s in SIDS})
for a in ("A", "B"):
    d = D[a]
    h1 = d["complete"] and c["complete"] and d["all"] >= c["all"] + 7; h2 = d["crit"] >= c["crit"]; h3 = d["stale"] + d["inv"] <= c["stale"] + c["inv"] + 1
    reg = (d["concl_fail"] <= c["concl_fail"] + 1 and d["mean_fail"] <= c["mean_fail"] + 2 and d["vocab_pass"] >= c["vocab_pass"] - 1 and d["banned"] <= c["banned"] + 2)
    tc = lambda x: sum(x[f"c_{s}_{i}"] for s in SIDS for i in (5, 6))
    print(f"   H1b 기준 5+6: {tc(c)}→{tc(d)} {ok(tc(d) >= tc(c) + 8)}")
    print(f"== {a} {ok(h1 and h2 and h3 and reg)}: H1 {ok(h1)} H2 {ok(h2)} H3 {ok(h3)} 회귀 {ok(reg)} (결론 {c['concl_fail']}→{d['concl_fail']}, 뜻 {c['mean_fail']}→{d['mean_fail']}, 어휘 {c['vocab_pass']}→{d['vocab_pass']}, 서식 {c['banned']}→{d['banned']})")
