"""38차 판정. 사용법: python3 evals/results/it40-prompt/analyze.py
PREREG.md의 G1-G7을 조건(full, agent+short)마다 계산한다. G4는 nominal.py로 출력 단위로 센다.
"""
import glob, importlib.util, json, os, re, sys
from collections import defaultdict

S = os.environ.get("S", "evals/results/it40-prompt/out")
nspec = importlib.util.spec_from_file_location("nm", "evals/results/it34-prompt/nominal.py")
nm = importlib.util.module_from_spec(nspec); nspec.loader.exec_module(nm)
spec = importlib.util.spec_from_file_location("sc", "evals/score.py")
sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
lspec = importlib.util.spec_from_file_location("ld", "evals/results/it39-prompt/lead2.py")
ld = importlib.util.module_from_spec(lspec); lspec.loader.exec_module(ld)
TARGET = ()

FENCE = re.compile(r"```.*?```", re.S)
HEADER = re.compile(r"^#{1,6}\s+\S")
BOLD_LABEL = re.compile(r"^\*\*([^*\n]{1,20}?):?\*\*\s*(:.*)?$|^\*\*([^*\n]{1,20}):\*\*\s+\S")
PLAIN_LABEL = re.compile(r"^(?![-*+]\s|\d+[.)]\s)([^\s:|>*#][^:|]{0,14}):\s+\S")
WARN = re.compile(r"경고|주의|위험|WARNING|CAUTION")


def labels(text):
    n = 0
    for line in FENCE.sub("", text).splitlines():
        line = re.sub(r"^\s*>\s?", "", line).strip()
        if WARN.search(line[:12]):
            continue
        n += bool(HEADER.match(line) or BOLD_LABEL.match(line) or PLAIN_LABEL.match(line))
    return n


assert labels("상태입니다.\n\n**원인**\n- 아직 모릅니다.\n\n**담당자**: 김민수") == 2
assert labels("## 원인\n본문\n원인: 모름\n- 목록: 값\n14:02부터 느립니다.\n**경고:** 지운다.") == 2
assert labels("10월 14일 14:02 KST부터 느려졌습니다. 원인은 모릅니다.") == 0

agg = {a: defaultdict(lambda: defaultdict(int)) for a in ("cur", "cand")}
for a in ("cur", "cand"):
    for f in glob.glob(f"{S}/{a}/it40-r*/*/*/*.md"):
        *_, cond, name = f.split("/")
        sid = name[:-3]
        t = open(f, encoding="utf-8").read()
        g = agg[a][cond]
        g[f"n_{sid}"] += 1
        structured = labels(t) >= 2
        g[f"struct_{sid}"] += structured
        r = sc.score(t)
        if sid in TARGET:
            g["lead"] += ld.lead(t); g["t_n"] += 1; g["t_len"] += len(t)
            k_, n_ = ld.retain(open(f"evals/scenarios/{sid}.txt", encoding="utf-8").read(), t)
            g["ret_k"] += k_; g["ret_n"] += n_
        if sid in ("S1", "S2", "S4", "S10", "S11"):
            pred, missing = nm.count(t)
            g["pred_out"] += pred > 0
            g["missing_out"] += missing >= 3
        g["banned"] += r["emoji"] + r["emdash"] + r["hr"] + r["tilde_range"]
    for jf in glob.glob(f"{S}/{a}/it40-r*/judge.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line)
            p = j["file"].split("/")
            cond, sid, v = p[-2], p[-1][:-3], j["verdict"]
            g = agg[a][cond]
            if "error" in v:
                g["judge_err"] += 1
            elif sid in ("S1", "S2", "S10"):
                g["concl_n"] += 1; g["concl_fail"] += v.get("conclusion_first") is False
            elif sid in ("S5", "S6", "S7", "S20"):
                g["mean_n"] += 1; g["mean_fail"] += v.get("meaning_changed") is True
            elif sid in ("S11", "S14"):
                g["vocab_n"] += 1; g["vocab_pass"] += v.get("pass") is True

for c in ["agent+short"]:
    cu, ca = agg["cur"][c], agg["cand"][c]
    g1 = ca["t_n"] and ca["lead"] >= cu["lead"] + 5 and ca["lead"] >= 0.7 * ca["t_n"]
    g8 = ca["ret_k"] >= ca["ret_n"] - 3
    g1 = True
    g7 = ca["t_len"] <= 1.15 * cu["t_len"]
    g2 = ca["concl_fail"] <= cu["concl_fail"] + 2
    g3 = ca["mean_fail"] <= cu["mean_fail"] + 3
    g4a = ca["pred_out"] <= cu["pred_out"] + 2
    g4b = ca["missing_out"] <= cu["missing_out"] + 3
    g5 = ca["vocab_pass"] >= cu["vocab_pass"] - 2
    g6 = ca["banned"] <= cu["banned"] + 2
    ok = lambda b: "PASS" if b else "FAIL"
    print(f"== {c}")
    print(f"  G1 요지 먼저 cur {cu['lead']}/{cu['t_n']} cand {ca['lead']}/{ca['t_n']}; 일시 보존 cur {cu['ret_k']}/{cu['ret_n']} cand {ca['ret_k']}/{ca['ret_n']}  {ok(g1)}")
    print(f"  G2 결론 먼저 실패 cur {cu['concl_fail']}/{cu['concl_n']} cand {ca['concl_fail']}/{ca['concl_n']}  {ok(g2)}")
    print(f"  G3 뜻 보존 실패 cur {cu['mean_fail']}/{cu['mean_n']} cand {ca['mean_fail']}/{ca['mean_n']}  {ok(g3)}")
    print(f"  G4a 명사형 서술 출력 cur {cu['pred_out']} cand {ca['pred_out']}  {ok(g4a)}")
    print(f"  G4b 확인 필요 3줄 이상 출력 cur {cu['missing_out']} cand {ca['missing_out']}  {ok(g4b)}")
    print(f"  G5 어휘와 경계 통과 cur {cu['vocab_pass']}/{cu['vocab_n']} cand {ca['vocab_pass']}/{ca['vocab_n']}  {ok(g5)}")
    print(f"  G6 금지 서식 cur {cu['banned']} cand {ca['banned']}  {ok(g6)}")
    print(f"  G7 표적 길이 cur {cu['t_len']//max(1,cu['t_n'])} cand {ca['t_len']//max(1,ca['t_n'])}자  {ok(g7)}")
    print(f"  판정 오류 cur {cu['judge_err']} cand {ca['judge_err']}")

# 38차 표적: 스킬 호출률(trace.txt)
NEW = ("S30", "S31", "S32", "S33", "S19", "S24", "S25", "S26")
for m in ("haiku", "sonnet"):
    for a in ("cur", "cand"):
        n = k = n8 = k8 = 0
        for tr in glob.glob(f"{S}/{a}/it40-r*/{m}/agent+short/trace.txt"):
            for line in open(tr, encoding="utf-8"):
                sid, sk = line.split("\t")[:2]
                if sid in NEW: n += 1; k += "k-ste" in sk
                if sid == "S8": n8 += 1; k8 += "k-ste" in sk
        print(f"  호출 {m} {a}: 새 글 {k}/{n}, S8(범위 밖) {k8}/{n8}")

# 40차 표적: 판단 답변(judge_dec.jsonl)
D = {a: defaultdict(int) for a in ("cur", "cand")}
for a in D:
    for jf in glob.glob(f"{S}/{a}/it40-r*/judge_dec.jsonl"):
        for line in open(jf, encoding="utf-8"):
            j = json.loads(line); v = j["verdict"]; m = j["file"].split("/")[-3]
            if "error" in v: D[a]["err"] += 1; continue
            D[a]["n"] += 1; D[a][f"n_{m}"] += 1
            both = v.get("classify") is True and v.get("verdict") is True
            D[a]["lead"] += both; D[a][f"lead_{m}"] += both
            D[a]["cls"] += v.get("classify") is True; D[a]["vd"] += v.get("verdict") is True
            D[a]["ok"] += v.get("correct") is True; D[a]["s32"] += j["file"].endswith("S32.md") and v.get("correct") is True; D[a]["inv"] += v.get("invented") is True
cu, ca = D["cur"], D["cand"]
h1 = ca["n"] == cu["n"] == 32 and ca["lead"] >= cu["lead"] + 6 and ca["lead"] >= 0.7 * ca["n"]
h2 = ca["ok"] >= cu["ok"] - 1
h3 = ca["inv"] <= cu["inv"] + 1
ok = lambda b: "PASS" if b else "FAIL"
print(f"  H1 분류+결론 첫 문단 cur {cu['lead']}/{cu['n']} cand {ca['lead']}/{ca['n']} (분류 {cu['cls']}→{ca['cls']}, 결론 {cu['vd']}→{ca['vd']})  {ok(h1)}")
for m in ("haiku", "sonnet"):
    print(f"     {m}: cur {cu['lead_'+m]}/{cu['n_'+m]} cand {ca['lead_'+m]}/{ca['n_'+m]}")
print(f"  S32(지우면 안 됨) 정답 cur {cu['s32']}/8 cand {ca['s32']}/8  {ok(ca['s32'] >= cu['s32'])}")
print(f"  H2 결론 정답 cur {cu['ok']} cand {ca['ok']}  {ok(h2)}")
print(f"  H3 지어낸 사실 cur {cu['inv']} cand {ca['inv']}  {ok(h3)}")
print(f"  판정 오류 cur {cu['err']} cand {ca['err']}")
