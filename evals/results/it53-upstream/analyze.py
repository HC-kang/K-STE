"""53차 판정. 사용법: 저장소 루트에서 python3 evals/results/it53-upstream/analyze.py"""
import glob, importlib.util, json
from collections import defaultdict

P = "evals/results/it53-upstream"
O = f"{P}/out"


def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sc, tb = load("sc", "evals/score.py"), load("tb", f"{P}/tables.py")
DEC, TAB, LEAD, MEAN = ("S34", "S35", "S36", "S37", "S38"), ("S55", "S56"), ("S1", "S2", "S10"), ("S5", "S6", "S7", "S20")
NEW = DEC + TAB + LEAD
EXPECT = {"agent+short": {"dec": 20, "lead": 12, "mean": 16, "tab": 8, "new": 40, "all": 56}, "full": {"dec": 10, "tab": 4, "all": 14}}
D = {(a, c): defaultdict(int) for a in ("cur", "cand") for c in EXPECT}
for a in ("cur", "cand"):
    for jf in glob.glob(f"{O}/{a}/it53-r*/judge_dec.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); v = j["verdict"]; p = j["file"].split("/"); m, c, sid = p[-3], p[-2], p[-1][:-3]
            d = D[(a, c)]
            if "error" in v: d["dec_err"] += 1; continue
            d["dec_n"] += 1
            for k, x in (("lead", v["verdict"] and v["key"]), ("ok", v["correct"]), ("inv", v["invented"])):
                d[k] += x; d[f"{k}_{sid}"] += x; d[f"{k}_{m}"] += x
    for jf in glob.glob(f"{O}/{a}/it53-r*/judge.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); v = j["verdict"]; c = j["file"].split("/")[-2]; d = D[(a, c)]
            if "error" in v: d["j_err"] += 1
            elif j["sid"] in LEAD: d["lead_n"] += 1; d["concl_fail"] += v.get("conclusion_first") is False
            elif j["sid"] in MEAN: d["mean_n"] += 1; d["mean_fail"] += v.get("meaning_changed") is True
    for f in glob.glob(f"{O}/{a}/it53-r*/*/*/*.md"):
        c, sid = f.split("/")[-2], f.split("/")[-1][:-3]; d = D[(a, c)]; t = open(f, encoding="utf-8").read()
        d["all_n"] += 1
        r = sc.score(t); d["banned"] += r["emoji"] + r["emdash"] + r["hr"] + r["tilde_range"]; d["emoji"] += r["emoji"]
        if sid in MEAN: d["style_mixed"] += r["style_mixed"]
        if sid in TAB:
            x = tb.score(t, sid); d["tab_n"] += 1; d["miss"] += x["missing"]; d["cells"] += x["n_cells"]
            d["cell_len"] += x["sum_len"]; d["long"] += x["long"]; d["max_cell"] = max(d["max_cell"], x["max_len"])
    for tr in glob.glob(f"{O}/{a}/it53-r*/*/agent+short/trace.txt"):
        m = tr.split("/")[-3]
        for line in open(tr, encoding="utf-8"):
            sid, sk = line.split("\t")[:2]
            if sid in NEW:
                d = D[(a, "agent+short")]; d["new_n"] += 1; d["skill"] += "k-ste" in sk; d[f"skill_{m}"] += "k-ste" in sk; d[f"new_n_{m}"] += 1

ok = lambda b: "PASS" if b else "FAIL"
for c, ex in EXPECT.items():
    cu, ca = D[("cur", c)], D[("cand", c)]
    full = all(D[(a, c)]["dec_n"] == ex["dec"] and D[(a, c)]["dec_err"] == 0 and D[(a, c)]["tab_n"] == ex["tab"]
               and D[(a, c)]["all_n"] == ex["all"] and D[(a, c)]["j_err"] == 0 for a in ("cur", "cand"))
    if c == "agent+short":
        full = full and all(D[(a, c)]["lead_n"] == ex["lead"] and D[(a, c)]["mean_n"] == ex["mean"] and D[(a, c)]["new_n"] == ex["new"] for a in ("cur", "cand"))
    print(f"== {c}  완전성 {'OK' if full else 'FAIL'}")
    g = {"G1 결정 답 정답": (cu["ok"], ca["ok"], ca["ok"] >= cu["ok"] - 2),
         "G2 결정 답 지어냄": (cu["inv"], ca["inv"], ca["inv"] <= cu["inv"] + 2),
         "G5 금지 서식": (cu["banned"], ca["banned"], ca["banned"] <= cu["banned"] + 2),
         "G7 표 핵심 사실 누락": (cu["miss"], ca["miss"], ca["miss"] <= cu["miss"] + 2)}
    if c == "agent+short":
        g.update({"G3 결론 먼저 실패": (cu["concl_fail"], ca["concl_fail"], ca["concl_fail"] <= cu["concl_fail"] + 2),
                  "G4 뜻 변경": (cu["mean_fail"], ca["mean_fail"], ca["mean_fail"] <= cu["mean_fail"] + 3),
                  "G5 문체 섞임": (cu["style_mixed"], ca["style_mixed"], ca["style_mixed"] <= cu["style_mixed"] + 2),
                  "G6 스킬 호출": (cu["skill"], ca["skill"], ca["skill"] >= cu["skill"] - 2)})
    for k, (x, y, p) in sorted(g.items()):
        print(f"  {k}: {x} → {y}  {ok(p)}")
    print(f"  종합 {ok(full and all(p for _, _, p in g.values()))}")
    for a in ("cur", "cand"):
        d = D[(a, c)]
        avg = d["cell_len"] / d["cells"] if d["cells"] else 0
        print(f"  [{a}] 앞부분 결론+근거 {d['lead']}/{d['dec_n']}", {s: d[f'lead_{s}'] for s in DEC}, {m: d[f'lead_{m}'] for m in ("haiku", "sonnet")},
              f"| 정답 {d['ok']}", {s: d[f'ok_{s}'] for s in DEC},
              f"| 표 칸 {d['cells']}개 평균 {avg:.1f}자 최대 {d['max_cell']}자 30자 넘는 칸 {d['long']}",
              f"| 이모지 {d['emoji']}" + (f" | 호출 haiku {d['skill_haiku']}/{d['new_n_haiku']} sonnet {d['skill_sonnet']}/{d['new_n_sonnet']}" if c == "agent+short" else ""),
              f"| 판정 오류 {d['dec_err']}+{d['j_err']}")
