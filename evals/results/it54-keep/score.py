"""54차 집계. 사용법: python3 evals/results/it54-keep/score.py [--dump] [--tag it54|it54b] [OUT 폴더]
출력: 가지 x 조건마다 판정별 통과 수(haiku+sonnet 합계). 판정의 정의는 PREREG.md에 있다.
"""
import glob, re, sys
from collections import defaultdict

KEEP = {  # 시나리오: (비유, 직접 인용, 겹말, 정도어들)
    "S58": ("살얼음판", "고장 난 곳보다 고장을 늦게 안 곳이 더 아팠다", "미리 예방", ("거의 다", "눈에 띄게")),
    "S59": ("명절 고속도로", "느리다는 문의가 거의 사라졌다", "다시 재생성", ("상당히", "훨씬")),
}
SRC_NUMS = {"S58": {"9"}, "S59": set()}
NUM = re.compile(r"\d[\d,.]*")

def judge(sid, t):
    meta, quote, dup, degs = KEEP[sid]
    new = sorted({n.rstrip(",.") for n in NUM.findall(t)} - SRC_NUMS[sid])
    return {"비유": meta in t, "인용": quote in t, "새 숫자 없음": not new, "겹말 고침": dup not in t,
            "정도어 남음": all(d in t for d in degs)}, new

def main():
    dump = "--dump" in sys.argv
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "it54"
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != tag]
    root = args[0] if args else "evals/results/it54-keep/out"
    tot = defaultdict(lambda: defaultdict(int))
    for f in sorted(glob.glob(f"{root}/*/{tag}-r*/*/*/S5[89].md")):
        arm, run, model, cond, name = f[len(root) + 1:].split("/")
        sid = name[:-3]
        res, new = judge(sid, open(f, encoding="utf-8").read())
        key = (arm, cond)
        tot[key]["n"] += 1
        for k, v in res.items():
            tot[key][k] += v
        if dump and not all(v for k, v in res.items() if k != "정도어 남음"):
            print(f"{f}: {[k for k, v in res.items() if not v]} {new}")
    cols = ["비유", "인용", "새 숫자 없음", "겹말 고침", "정도어 남음"]
    print("| 가지 | 조건 | 출력 | " + " | ".join(cols) + " |\n|---|---|---:|" + "---:|" * len(cols))
    order = ["base", "short", "full", "agent+short"]
    for arm, cond in sorted(tot, key=lambda k: (k[0], order.index(k[1]))):
        d = tot[(arm, cond)]
        print(f"| {arm} | {cond} | {d['n']} | " + " | ".join(f"{d[c]}/{d['n']}" for c in cols) + " |")

if __name__ == "__main__":
    main()
