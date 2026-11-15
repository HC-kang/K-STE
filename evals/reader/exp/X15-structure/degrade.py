#!/usr/bin/env python3
"""X15 2부: 사람이 실제로 하는 대충 읽기를 글에 기계적으로 적용한 뒤 읽힌다. 사전 등록은 PREREG.md의 2부다.
읽기 방식(같은 글에 같은 규칙, 모델 판단 없음):
- head: 앞 250자만 읽는다.
- skip: 문장(목록 항목은 한 문장)을 절반만 읽는다. 어떤 문장을 건너뛸지는 메모와 문장 순번으로 고정한 난수다.
- scan: F자 훑기. 헤더와 라벨 줄은 다 읽고, 나머지 줄은 앞 20자만 읽는다.
- keyword: 키워드만. 숫자, 영문, 코드, 굵은 글씨는 남기고, 체언은 조사를 떼고 남기고, 서술어(어미로 끝나는 어절)는 버린다.
독자: Grok, Gemini(agy, gemini-3.8-flash-low). Gemini는 전체 읽기(full)도 한다. 글은 X15의 Sonnet 글이다.
사용법: python3 degrade.py <selftest|read|analyze>
"""
import hashlib, json, os, re, subprocess, sys, tempfile, threading
from pathlib import Path

EXP = Path(__file__).resolve().parent
sys.path.insert(0, str(EXP.parent.parent))
import reader as R  # noqa: E402

OUT = EXP / "out"
CONDS = ["base", "full-old", "full-new"]
MODES = ["full", "head", "skip", "scan", "keyword"]
READERS = {"grok": ["head", "skip", "scan", "keyword"], "gemini": MODES}
GEM = threading.Semaphore(int(os.environ.get("KSTE_LIMIT_GEMINI", 6)))
EMPTY = tempfile.mkdtemp(prefix="kste-gem-")

SENT = re.compile(r"(?<=[.?!])\s+")
LABEL = re.compile(r"^\s*(#{1,6}\s|\*\*[^*]{1,30}\*\*\s*:?\s*$|\*\*[^*]{1,30}:?\*\*)")
JOSA = re.compile(r"(은|는|이|가|을|를|에서|에게|에|으로|로|와|과|의|도|만|까지|부터|께서|께|이나|나|이며|며)$")
PRED = re.compile(r"(다|요|죠|고|며|면|서|게|지|니다|습니다|음|함|됨|임|는데|지만|도록|려면|는|은|던|을|야|아|어|여|오|시오|세요)[.,!?]?$")
KEEP = re.compile(r"[0-9A-Za-z`%]")


def units(text):
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if LABEL.match(line) or re.match(r"^\s*([-*+]|\d+[.)])\s", line):
            out.append(line)
        else:
            out += [s for s in SENT.split(line) if s.strip()]
    return out


def skip(text, mid):
    return "\n".join(u for i, u in enumerate(units(text))
                     if int(hashlib.md5(f"{mid}|{i}".encode()).hexdigest(), 16) % 2 == 0)


def scan(text):
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        out.append(line if LABEL.match(line) else line[:20] + "…")
    return "\n".join(out)


def keyword(text):
    words = []
    for line in text.splitlines():
        bolds = re.findall(r"\*\*([^*]+)\*\*", line)
        for w in re.sub(r"\*\*[^*]+\*\*", " ", line).split():
            w = w.strip("-*#>|()[]\"'“”‘’,")
            if not w:
                continue
            if KEEP.search(w):
                words.append(w)
            elif not PRED.search(w):
                stem = JOSA.sub("", w).strip("‘’'\"“”")
                if len(stem) >= 2:
                    words.append(stem)
        words += bolds
        words.append("/")
    return re.sub(r"(/\s*)+", "/ ", " ".join(words)).strip(" /")


def view(text, mode, mid):
    return {"full": text, "head": text[:R.SKIM_CHARS], "skip": skip(text, mid), "scan": scan(text),
            "keyword": keyword(text)}[mode]


NOTE = {"full": "", "head": "너는 바빠서 글의 앞부분만 읽었다. 아래가 네가 읽은 부분 전부다.",
        "skip": "너는 띄엄띄엄 읽어서 문장 절반을 건너뛰었다. 아래가 네가 읽은 문장 전부다.",
        "scan": "너는 줄마다 앞부분만 훑어 읽었다. 아래가 네 눈에 들어온 부분 전부다.",
        "keyword": "너는 눈에 띄는 단어만 골라 읽었다. 아래가 네가 읽은 단어 전부다. 줄이 바뀐 곳은 /로 표시했다."}


def gemini(prompt):
    with GEM:
        p = subprocess.run(["agy", "-p", prompt, "--model", "gemini-3.8-flash-low", "--print-timeout", "300s"],
                           capture_output=True, text=True, cwd=EMPTY, timeout=420)
        if p.returncode != 0:
            raise RuntimeError(p.stderr[-300:])
        return p.stdout


def ask(reader, text, qs, note):
    p = R.READ_PROMPT.format(persona=note, text=text, questions=R.qblock(qs))
    for i in range(3):
        try:
            raw = gemini(p) if reader == "gemini" else R.call(reader, p, R.answer_schema(len(qs)))
            ans = R.first_json(raw)
            return [str(ans.get(f"Q{k + 1}", "E")).strip()[:1].upper() for k in range(len(qs))]
        except Exception as e:
            R.log(f"retry {reader} {i + 1}/3: {e}")
    raise RuntimeError(f"{reader} failed")


def read_one(job):
    it, c, reader, mode = job
    f = OUT / "degraded" / mode / c / reader / f"{it['id']}.json"
    if f.exists():
        return
    text = view((OUT / "texts" / c / "sonnet" / f"{it['id']}.md").read_text(), mode, it["id"])
    vf = OUT / "views" / mode / c / f"{it['id']}.md"
    vf.parent.mkdir(parents=True, exist_ok=True)
    vf.write_text(text)
    ans = ask(reader, text, it["questions"], NOTE[mode])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"answers": ans, "gold": [q["answer"] for q in it["questions"]], "chars": len(text)}))


def recs(mode, c, reader):
    return {f.stem: [json.loads(f.read_text())] for f in (OUT / "degraded" / mode / c / reader).glob("*.json")}


def analyze():
    rows = ["| 독자 | 읽기 | base 정답률 / 오독률 | full-old | full-new | 정답률 차이 new-old [95% CI] | 오독률 차이 new-old [95% CI] | 남은 글자 old → new |",
            "|---|---|---|---|---|---|---|---|"]
    for reader, modes in READERS.items():
        for m in modes:
            rs = {c: recs(m, c, reader) for c in CONDS}
            if not all(rs.values()):
                continue
            cell = lambda c: (lambda r: f"{r['acc']*100:.1f}% / {r['misread']*100:.1f}%")(R.rates([x for v in rs[c].values() for x in v]))
            ids = sorted(set(rs["full-old"]) & set(rs["full-new"]))
            da = R.boot([R.rates(rs["full-new"][i])["acc"] - R.rates(rs["full-old"][i])["acc"] for i in ids])
            dm = R.boot([R.rates(rs["full-new"][i])["misread"] - R.rates(rs["full-old"][i])["misread"] for i in ids])
            ch = {c: sum(v[0]["chars"] for v in rs[c].values()) // len(rs[c]) for c in ("full-old", "full-new")}
            rows.append(f"| {reader} | {m} | {cell('base')} | {cell('full-old')} | {cell('full-new')} | "
                        f"{da[0]*100:+.1f}%p [{da[1]*100:+.1f}, {da[2]*100:+.1f}] | {dm[0]*100:+.1f}%p [{dm[1]*100:+.1f}, {dm[2]*100:+.1f}] | {ch['full-old']} → {ch['full-new']} |")
    rep = "\n".join(rows) + "\n"
    (OUT / "degraded-report.md").write_text(rep)
    print(rep)


def selftest():
    t = "10월 14일부터 결제가 느려졌습니다.\n\n**원인**\n- 아직 모릅니다.\n- 배포와 관련이 있는지 확인하고 있습니다.\n\n**담당자**: 김민수"
    assert "**원인**" in scan(t) and "**담당자**: 김민수" in scan(t)
    k = keyword(t)
    assert "10월" in k and "원인" in k and "모릅니다" not in k and "결제" in k, k
    assert skip(t, "F01") == skip(t, "F01") and len(units(t)) == 5
    print("selftest ok |", k, "|", scan(t).replace("\n", " ⏎ "))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "selftest":
        selftest()
    if cmd == "read":
        its = R.items()
        from concurrent.futures import ThreadPoolExecutor
        # 독자마다 풀을 따로 둔다. 한 풀에 섞으면 느린 Grok 작업이 칸을 잡고 Gemini를 굶긴다.
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda r: R.pmap(read_one, [(it, c, r, m) for it in its for c in CONDS for m in READERS[r]],
                                         workers=int(os.environ.get(f"KSTE_LIMIT_{r.upper()}", 6))), READERS))
    if cmd in ("read", "analyze"):
        analyze()
