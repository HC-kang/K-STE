"""41차 판정. 사용법: 저장소 루트에서 python3 evals/results/it42-prompt/analyze.py"""
import glob, json, importlib.util
from collections import defaultdict
O = "evals/results/it42-prompt/out"
sp = importlib.util.spec_from_file_location("sc", "evals/score.py"); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc)
ARMS = ("cur", "C")
D = {a: defaultdict(int) for a in ARMS}
for a in ARMS:
    for jf in glob.glob(f"{O}/{a}/it42-r*/judge_dec.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); v = j["verdict"]; p = j["file"].split("/"); m, sid = p[-3], p[-1][:-3]
            if "error" in v: D[a]["err"] += 1; continue
            d = D[a]; d["n"] += 1
            lead = v["verdict"] and v["key"]
            for k, x in (("lead", lead), ("vd", v["verdict"]), ("key", v["key"]), ("ok", v["correct"]), ("inv", v["invented"])):
                d[k] += x; d[f"{k}_{sid}"] += x; d[f"{k}_{m}"] += x
            d[f"n_{sid}"] += 1; d[f"n_{m}"] += 1
    for jf in glob.glob(f"{O}/{a}/it42-r*/judge.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); sid = j["file"].split("/")[-1][:-3]; v = j["verdict"]; d = D[a]
            if "error" in v: d["jerr"] += 1
            elif sid in ("S1",): d["concl_fail"] += v.get("conclusion_first") is False
            elif sid in ("S5", "S6", "S7", "S20"): d["mean_fail"] += v.get("meaning_changed") is True
            elif sid in ("S11", "S14"): d["vocab_pass"] += v.get("pass") is True
    for f in glob.glob(f"{O}/{a}/it42-r*/*/*/*.md"):
        r = sc.score(open(f, encoding="utf-8").read()); D[a]["banned"] += r["emoji"] + r["emdash"] + r["hr"] + r["tilde_range"]
    for tr in glob.glob(f"{O}/{a}/it42-r*/haiku/agent+short/trace.txt"):
        for line in open(tr, encoding="utf-8"):
            sid, sk = line.split("\t")[:2]
            if sid in ("S34", "S35", "S36", "S37", "S38"): D[a]["hn"] += 1; D[a]["hk"] += "k-ste" in sk
# 완전성: 표적 판정은 팔마다 고유 파일 40개, 회귀 판정은 팔마다 28개(S1 4, S5-S7 S20 16, S11 S14 8)가 오류 없이 있어야 한다.
for a in ARMS:
    fs = [json.loads(l)["file"] for jf in glob.glob(f"{O}/{a}/it42-r*/judge_dec.jsonl") for l in open(jf, encoding="utf-8")]
    rg = [l for jf in glob.glob(f"{O}/{a}/it42-r*/judge.jsonl") for l in open(jf, encoding="utf-8")]
    D[a]["complete"] = len(set(fs)) == len(fs) == 40 and D[a]["err"] == 0 and len(rg) == 28 and D[a]["jerr"] == 0
    print(a, "완전성", "OK" if D[a]["complete"] else f"부족: 표적 {len(fs)}(고유 {len(set(fs))}), 오류 {D[a]['err']}, 회귀 {len(rg)}, 회귀 오류 {D[a]['jerr']}")
cu = D["cur"]; ok = lambda b: "PASS" if b else "FAIL"
print(f"cur: 앞부분 결론+근거 {cu['lead']}/{cu['n']} (결론 {cu['vd']}, 근거 {cu['key']}), 정답 {cu['ok']}, 지어냄 {cu['inv']}, 판정 오류 {cu['err']}")
for a in ("C",):
    ca = D[a]
    h1 = ca["complete"] and cu["complete"] and ca["lead"] >= cu["lead"] + 6 and ca["lead"] >= 28
    h2 = ca["ok"] >= cu["ok"] - 1 and all(ca[f"ok_{s}"] >= cu[f"ok_{s}"] - 1 for s in ("S35", "S36"))
    h3 = ca["inv"] <= cu["inv"] + 1
    reg = (ca["concl_fail"] <= cu["concl_fail"] + 2 and ca["mean_fail"] <= cu["mean_fail"] + 3
           and ca["vocab_pass"] >= cu["vocab_pass"] - 2 and ca["banned"] <= cu["banned"] + 2)
    print(f"== {a}  {'PASS' if h1 and h2 and h3 and reg else 'FAIL'}")
    print(f"  H1 앞부분 결론+근거 {ca['lead']}/{ca['n']} (결론 {ca['vd']}, 근거 {ca['key']})  {ok(h1)}")
    print(f"  H2 정답 {ca['ok']} (S35 {cu['ok_S35']}→{ca['ok_S35']}, S36 {cu['ok_S36']}→{ca['ok_S36']})  {ok(h2)}")
    print(f"  H3 지어냄 {ca['inv']}  {ok(h3)}")
    print(f"  회귀 결론 {cu['concl_fail']}→{ca['concl_fail']}, 뜻 {cu['mean_fail']}→{ca['mean_fail']}, 어휘 {cu['vocab_pass']}→{ca['vocab_pass']}, 서식 {cu['banned']}→{ca['banned']}  {ok(reg)}")
for a in ARMS:
    d = D[a]
    print(a, "시나리오별 결론+근거", {s: f"{d['lead_'+s]}/{d['n_'+s]}" for s in ("S34", "S35", "S36", "S37", "S38")},
          "모델별", {m: f"{d['lead_'+m]}/{d['n_'+m]}" for m in ("haiku", "sonnet")}, f"haiku 호출 {d['hk']}/{d['hn']}", f"판정 오류 {d['err']}+{d['jerr']}")
for a in ARMS:
    fs = [f for f in glob.glob(f"{O}/{a}/it42-r*/*/agent+short/S3[4-8].md")]
    print(a, "표적 평균 길이", sum(len(open(f, encoding="utf-8").read()) for f in fs) // max(1, len(fs)), "자")
