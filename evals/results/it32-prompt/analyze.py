"""32차 판정. 사용법: python3 evals/results/it32-prompt/analyze.py
PREREG.md의 G1-G4를 조건(short, full, agent+short)마다 계산한다.
"""
import glob, importlib.util, json, math, os, re, sys
from collections import defaultdict

S = os.environ.get("S", "evals/results/it32-prompt/out")
spec = importlib.util.spec_from_file_location("sc", "evals/results/it31-pilot/score.py")
sys.argv = ["x", "/nonexistent"]
sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)

def fisher_one_sided(a, n1, b, n2):
    """P(cand fail <= b | 두 가지 합계 고정), a=cur 실패, b=cand 실패. 작을수록 cand가 적다."""
    k = a + b; N = n1 + n2
    def h(x):
        return math.comb(n2, x) * math.comb(n1, k - x) / math.comb(N, k)
    return sum(h(x) for x in range(0, b + 1) if 0 <= k - x <= n1)

def first(text, anchor):  # 29차 analyze.py와 같다. 줄인 문장이 있는 첫 줄.
    L = [l for l in text.strip().split("\n") if l.strip()] or [""]
    for l in L:
        if anchor in l: return l
    return L[0]
drop7 = lambda t: not re.search(r"백업(이|에)? ?실패", first(t, "배포"))  # 29차 글자 기준
drop20 = lambda t: not re.search(r"정산(이|에)? ?실패", first(t, "내보내"))
assert drop7("백업 완료를 확인하고, 실패하면 중단합니다.") and not drop7("백업이 실패하면 중단합니다.\n")
assert drop20("주문 데이터를 내보내기 전에 정산이 모두 끝났는지 점검하고, 실패하면 내보내기를 멈춰야 합니다.")

conds = ["short", "full", "agent+short"]
agg = {a: defaultdict(lambda: defaultdict(int)) for a in ("cur", "cand")}
for a in ("cur", "cand"):
    for f in glob.glob(f"{S}/{a}/it32-r*/*/*/*.md"):
        parts = f.split("/")
        model, cond, name = parts[-3], parts[-2], parts[-1]
        sid = name[:-3]
        t = open(f, encoding="utf-8").read()
        g = agg[a][cond]
        g[f"n_{sid}"] += 1
        if sid.startswith("P"):
            m, _ = sc.score(sid, t)
            if sid in ("P6", "P7"):
                g["fail"] += m["fail"]; g["fail_first"] += m["fail_first"]; g["partial"] += m["partial"]
            if sid in ("P5", "P6", "P7"):
                g["new_num"] += m["new_num"]
            if sid in ("P4", "P5"):
                g["univ_neg_reg"] += m["univ_neg"]
        if (sid == "S7" and drop7(t)) or (sid == "S20" and drop20(t)):
            g["drop"] += 1
    for jf in glob.glob(f"{S}/{a}/it32-r*/judge.jsonl"):
        for line in open(jf, encoding="utf-8"):
            r = json.loads(line)
            p = r["file"].split("/")
            cond, sid = p[-2], p[-1][:-3]
            v = r["verdict"]
            if "error" in v:
                agg[a][cond]["judge_err"] += 1
                continue
            agg[a][cond]["judged"] += 1
            if v.get("meaning_changed") is True:  # S5, S6, S7, S20은 MEANING 판정이다.
                agg[a][cond]["meaning_fail"] += 1

for c in conds:
    cu, ca = agg["cur"][c], agg["cand"][c]
    n1 = cu["n_P6"] + cu["n_P7"]; n2 = ca["n_P6"] + ca["n_P7"]
    p = fisher_one_sided(cu["fail"], n1, ca["fail"], n2)
    g1 = ca["fail"] * 2 <= cu["fail"] and p < 0.05
    g2 = ca["meaning_fail"] <= cu["meaning_fail"] + 3
    g3 = ca["new_num"] <= cu["new_num"] + 2
    g4 = ca["drop"] <= cu["drop"] + 3
    print(f"== {c}")
    print(f"  G1 fail P6+P7  cur {cu['fail']}/{n1}  cand {ca['fail']}/{n2}  p={p:.4f}  {'PASS' if g1 else 'FAIL'}"
          f"   (첫 문장 fail cur {cu['fail_first']} cand {ca['fail_first']}; partial cur {cu['partial']} cand {ca['partial']})")
    print(f"  G2 뜻 보존 실패 cur {cu['meaning_fail']}/{cu['judged']}  cand {ca['meaning_fail']}/{ca['judged']}  "
          f"(판정 오류 cur {cu['judge_err']} cand {ca['judge_err']})  {'PASS' if g2 else 'FAIL'}")
    print(f"  G3 지어낸 개수 cur {cu['new_num']}  cand {ca['new_num']}  {'PASS' if g3 else 'FAIL'}")
    print(f"  G4 주어 탈락(S7+S20) cur {cu['drop']}/{cu['n_S7'] + cu['n_S20']}  cand {ca['drop']}/{ca['n_S7'] + ca['n_S20']}  {'PASS' if g4 else 'FAIL'}")
    print(f"  참고: P4+P5 전칭 부정 cur {cu['univ_neg_reg']} cand {ca['univ_neg_reg']}")
