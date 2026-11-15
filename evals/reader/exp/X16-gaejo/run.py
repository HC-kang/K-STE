#!/usr/bin/env python3
"""X16: 요지 먼저(bluf)와 개조식 명사형 항목(gaejo)을 X15 full-new와 비교한다. 사전 등록은 PREREG.md다.
글쓴이는 Sonnet, 읽기는 X15 2부(degrade.py)와 같다. full-new 글과 응답은 X15 것을 그대로 쓴다.
사용법: python3 run.py <write|read|analyze>
"""
import os, shutil, sys
from pathlib import Path
EXP = Path(__file__).resolve().parent
X15 = EXP.parent / "X15-structure"
sys.path[:0] = [str(X15), str(EXP.parent.parent)]
import reader as R, run as X, degrade as D  # noqa: E402

D.OUT = EXP / "out"
D.CONDS = ["full-new", "bluf", "gaejo", "bluf-gaejo", "gaejo2"]
NEW = D.CONDS[1:]


def write_one(job):
    it, c = job
    f = D.OUT / "texts" / c / "sonnet" / f"{it['id']}.md"
    if f.exists():
        return
    t = R.call("sonnet", R.memo(it), system=R.BASE_SYS + "\n\n" + (EXP / "prompts" / f"{c}.txt").read_text())
    assert t.strip(), f
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t)


def link_base():
    # ponytail: X15의 full-new 글과 응답을 복사해 짝 비교에 쓴다.
    for sub in ("texts/full-new", *[f"degraded/{m}/full-new" for m in D.MODES]):
        if (X15 / "out" / sub).exists() and not (D.OUT / sub).exists():
            shutil.copytree(X15 / "out" / sub, D.OUT / sub)


def analyze():
    import json
    rows = ["| 독자 | 읽기 | " + " | ".join(D.CONDS) + " | " + " | ".join(f"{c}-new [95% CI]" for c in NEW) + " |",
            "|" + "---|" * (2 + len(D.CONDS) + len(NEW))]
    for reader, modes in D.READERS.items():
        for m in modes:
            rs = {c: D.recs(m, c, reader) for c in D.CONDS}
            if not all(rs.values()):
                continue
            cells = [f"{R.rates([x for v in rs[c].values() for x in v])['acc']*100:.1f}% / {R.rates([x for v in rs[c].values() for x in v])['misread']*100:.1f}%" for c in D.CONDS]
            ds = []
            for c in NEW:
                ids = sorted(set(rs[c]) & set(rs["full-new"]))
                d = R.boot([R.rates(rs[c][i])["acc"] - R.rates(rs["full-new"][i])["acc"] for i in ids])
                ds.append(f"{d[0]*100:+.1f}%p [{d[1]*100:+.1f}, {d[2]*100:+.1f}]")
            rows.append(f"| {reader} | {m} | " + " | ".join(cells + ds) + " |")
    lens = {c: sum(len(f.read_text()) for f in (D.OUT / "texts" / c / "sonnet").glob("*.md")) // 40 for c in D.CONDS}
    rep = "\n".join(rows) + f"\n\n셀은 정답률 / 오독률이다. 평균 길이(자): {lens}\n"
    (D.OUT / "report.md").write_text(rep)
    print(rep)


if __name__ == "__main__":
    cmd, its = sys.argv[1], R.items()
    if cmd == "write":
        link_base()
        R.pmap(write_one, [(it, c) for it in its for c in NEW], workers=8)
    if cmd == "read":
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda r: R.pmap(D.read_one, [(it, c, r, m) for it in its for c in NEW for m in D.READERS[r]],
                                         workers=int(os.environ.get(f"KSTE_LIMIT_{r.upper()}", 6))), D.READERS))
    if cmd in ("read", "analyze"):
        analyze()
