#!/usr/bin/env python3
"""X15-structure: 옛 서식(K10 "줄글이 기본", full-old)과 새 서식(K10 "라벨과 목록", full-new)을 독자 패널로 비교한다.
독자는 세 회사 모델(Grok, Codex, Haiku)이고, 페르소나 7개를 읽는 방식까지 바꿔 가며 준다. 사전 등록은 PREREG.md다.
사용법: python3 run.py <write|read|analyze|all> ; 응답은 out/에 저장하고, 파일이 있으면 다시 호출하지 않는다.
"""
import hashlib, json, sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
sys.path.insert(0, str(EXP.parent.parent))
import reader as R  # noqa: E402

OUT = EXP / "out"
CONDS = ["base", "full-old", "full-new"]
WRITERS = ["sonnet", "haiku"]
# 페르소나: 누구인지와 어떻게 읽는지를 함께 준다. 같은 메모는 조건이 달라도 같은 페르소나를 받는다(짝 비교).
PERSONAS = {
    "P1": "너는 마케팅팀 직원이다. 개발 용어에 익숙하지 않고, 글을 처음부터 끝까지 천천히 읽는다.",
    "P2": "너는 입사 3개월 차 백엔드 개발자다. 사내 사정을 아직 잘 모르고, 글을 꼼꼼히 읽는다.",
    "P3": "너는 회의 사이에 휴대폰으로 글을 여는 팀장이다. 30초 안에 훑어보고, 굵은 글씨와 첫 줄 위주로 읽는다.",
    "P4": "너는 새벽 3시에 알림을 받은 온콜 SRE다. 졸린 상태에서 지금 해야 할 일과 기한만 찾아 읽는다.",
    "P5": "너는 한국어가 모국어가 아닌 개발자다. 한국어는 중급이라 긴 문장과 어미를 자주 헷갈린다.",
    "P6": "너는 고객 문의 전화를 받으면서 이 글을 보는 고객지원 상담원이다. 고객에게 바로 답해야 해서 빨리 읽는다.",
    "P7": "너는 재무·법무 담당자다. 숫자, 날짜, 의무와 허락의 표현만 정확히 확인한다.",
}
# 독자별 페르소나 수: Grok(주 독자)은 메모마다 2개, Codex(Sonnet 글만)와 Haiku는 1개, Haiku 훑기(앞 250자)는 페르소나 없이 1번.
PLAN = {"grok": 2, "codex": 1, "haiku": 1, "haiku-skim": 1}


def personas_for(mid, reader):
    keys = sorted(PERSONAS, key=lambda k: hashlib.md5(f"{mid}|{reader}|{k}".encode()).hexdigest())
    return keys[:PLAN[reader]]


def system_for(c):
    return R.system_for("base") if c == "base" else R.BASE_SYS + "\n\n" + (EXP / "prompts" / f"{c}.txt").read_text()


def write_one(job):
    it, c, w = job
    f = OUT / "texts" / c / w / f"{it['id']}.md"
    if f.exists():
        return
    t = R.call(w, R.memo(it), system=system_for(c))
    assert t.strip(), f
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(t)


def read_one(job):
    it, c, w, reader, p = job
    f = OUT / "answers" / c / w / reader / (p or "none") / f"{it['id']}.json"
    if f.exists():
        return
    text = (OUT / "texts" / c / w / f"{it['id']}.md").read_text()
    persona = PERSONAS[p] + " 평소처럼 읽는다." if p else ""
    ans = R.ask(reader, text, it["questions"], persona)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"answers": ans, "gold": [q["answer"] for q in it["questions"]]}))


def jobs_read():
    out = []
    for it in R.items():
        for c in CONDS:
            for w in WRITERS:
                for reader in PLAN:
                    if reader == "codex" and w != "sonnet":
                        continue
                    for p in ([None] if reader == "haiku-skim" else personas_for(it["id"], reader)):
                        out.append((it, c, w, reader, p))
    return out


def recs(c, reader=None, persona=None, writer=None):
    rs = {}
    for f in (OUT / "answers" / c).glob("*/*/*/*.json"):
        w, r, p = f.parts[-4], f.parts[-3], f.parts[-2]
        if (reader and r != reader) or (persona and p != persona) or (writer and w != writer):
            continue
        rs.setdefault(f.stem, []).append(json.loads(f.read_text()))
    return rs


def diff(a, b, **kw):
    """메모 단위로 짝지은 정답률과 오독률 차이(b - a)와 95% 신뢰구간."""
    ra, rb = recs(a, **kw), recs(b, **kw)
    ids = sorted(set(ra) & set(rb))
    acc = [R.rates(rb[i])["acc"] - R.rates(ra[i])["acc"] for i in ids]
    mis = [R.rates(rb[i])["misread"] - R.rates(ra[i])["misread"] for i in ids]
    return R.boot(acc), R.boot(mis), len(ids)


def cmd_analyze():
    rows = []
    def line(label, **kw):
        cells = []
        for c in CONDS:
            rr = [x for v in recs(c, **kw).values() for x in v]
            m = R.rates(rr) if rr else None
            cells.append(f"{m['acc']*100:.1f}% / {m['misread']*100:.1f}% (n={m['n']})" if m else "-")
        (da, dm, n) = diff("full-old", "full-new", **kw)
        rows.append(f"| {label} | " + " | ".join(cells) +
                    f" | {da[0]*100:+.1f}%p [{da[1]*100:+.1f}, {da[2]*100:+.1f}] | {dm[0]*100:+.1f}%p [{dm[1]*100:+.1f}, {dm[2]*100:+.1f}] |")
    for r in PLAN:
        line(r, reader=r)
    for p in PERSONAS:
        line(f"Grok {p}", reader="grok", persona=p)
    for p in PERSONAS:
        line(f"전체 독자 {p}", persona=p)
    lens = {c: sum(len(f.read_text()) for f in (OUT / "texts" / c).glob("*/*.md")) // max(1, len(list((OUT / "texts" / c).glob("*/*.md")))) for c in CONDS}
    head = "| 독자 | " + " | ".join(f"{c} 정답률 / 오독률" for c in CONDS) + " | 정답률 차이 new-old [95% CI] | 오독률 차이 new-old [95% CI] |"
    rep = "\n".join([head, "|" + "---|" * (len(CONDS) + 3)] + rows) + f"\n\n평균 길이(자): {lens}\n"
    (OUT / "report.md").write_text(rep)
    print(rep)


if __name__ == "__main__":
    cmd = sys.argv[1]
    its = R.items()
    if cmd in ("write", "all"):
        R.pmap(write_one, [(it, c, w) for it in its for c in CONDS for w in WRITERS], workers=8)
    if cmd in ("read", "all"):
        js = jobs_read()
        R.log(f"read jobs {len(js)}")
        R.pmap(read_one, js, workers=12)
    if cmd in ("analyze", "all"):
        cmd_analyze()
