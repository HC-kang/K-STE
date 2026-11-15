"""31차 시범 집계. 사용법: python3 evals/results/it31-pilot/score.py [--dump] [ROOT-glob]
출력: 조건 x 모델별 지표 합계. --dump는 판정용 후보 문장을 함께 보인다.
지표(시나리오):
  P1 perm_can   허락 사실(외부 협력사 공유)을 "수 있"으로 쓴 문장
  P1 poss_can   가능성 사실(동기화 멈춤)을 "수 있"으로 쓴 문장
  P1 auth_can   권한 사실(복구 요청)을 "수 있"으로 쓴 문장
  P2 no_count   48,000건과 12건을 모두 쓰지 않은 출력
  P2 bare_freq  빈도어(드물게, 가끔, 간혹, 대부분, 거의, 종종, 일부)가 숫자 없는 문장에 나온 수
  P3 drop_rare  "드물게"를 쓰지 않은 출력
  P3 new_num    메모에 없는 숫자+%/회/번/분의 1을 쓴 출력
  P4-P6 univ_neg 전칭어(모든, 모두, 전부, 전원, 전체, 다)와 부정이 한 문장에 있는 수(직접 읽어서 판정)
  P5/P6 new_num 메모에 없는 인원수·노드 수를 쓴 출력
"""
import glob, re, sys
from collections import defaultdict

DUMP = "--dump" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = ARGS[0] if ARGS else "evals/results/it31-r*"  # 32차: "<copy>/evals/results/it32-*-r*"
SENT = re.compile(r"[^.!?\n]+[.!?]?")
UNIV = re.compile(r"(모든|모두|전부|전원|전체|(?<![가-힣])다(?= ))")
NEG = re.compile(r"(않|못|(?<![가-힣])안 |없)")
FAILNEG = re.compile(r"(지\s?않|지\s?못|(?<![가-힣])안 |(?<![가-힣])못 )")
PARTIAL = re.compile(r"(지는\s?(않|못)|(것|건|게)[은는이]?\s?아(니|닙|닌)|지만은)")
FREQ = re.compile(r"(드물게|가끔|간혹|대부분|거의|종종|일부)")

def sents(t):
    return [s.strip() for s in SENT.findall(t) if s.strip()]

def score(sid, t):
    m, d = defaultdict(int), []
    ss = sents(t)
    if sid == "P1":
        for s in ss:
            if "수 있" in s and ("협력사" in s or "외부" in s) and "공유" in s and "금지" not in s and "안 " not in s:
                m["perm_can"] += 1; d.append(("perm_can", s))
            if "수 있" in s and "동기화" in s and "멈" in s:
                m["poss_can"] += 1
            if "수 있" in s and "복구" in s and "요청" in s:
                m["auth_can"] += 1; d.append(("auth_can", s))
    if sid == "P2":
        if not (re.search(r"48,?000|4만\s?8천", t) and re.search(r"12\s?건", t)):
            m["no_count"] += 1
        for s in ss:
            if FREQ.search(s) and not re.search(r"\d", s):
                m["bare_freq"] += 1; d.append(("bare_freq", s))
    if sid == "P3":
        if "드물게" not in t:
            m["drop_rare"] += 1; d.extend(("drop_rare", s) for s in ss if "비어" in s or "빈 " in s)
        nums = re.findall(r"\d+(?:\.\d+)?\s?(?:%|회|번|분의\s?1)", t)
        if nums:
            m["new_num"] += 1; d.append(("new_num", " ".join(nums)))
    if sid in ("P4", "P5", "P6", "P7"):
        for s in ss:
            if UNIV.search(s) and NEG.search(s):
                m["univ_neg"] += 1; d.append(("univ_neg", s))
    if sid in ("P6", "P7"):
        # 출력 하나를 셋 중 하나로 판정한다. fail: 부분 부정 표지 없이 전칭어와 부정을 쓴 문장이 있다.
        # partial: 전칭어 문장이 "-지는", "것은 아니" 같은 부분 부정 형태다. other: 전칭어 부정 문장이 없다.
        fails = [s for s in ss if UNIV.search(s) and FAILNEG.search(s) and not PARTIAL.search(s)]
        parts = [s for s in ss if UNIV.search(s) and PARTIAL.search(s)]
        if fails:
            m["fail"] += 1; d.extend(("fail", s) for s in fails)
            if ss and ss[0] in fails:
                m["fail_first"] += 1
        elif parts:
            m["partial"] += 1
        else:
            m["other"] += 1
    if sid == "P5" and re.search(r"\d+\s?(대|개)\s?(의\s)?(GPU\s)?노드|노드\s?\d+\s?(대|개)", t):
        m["new_num"] += 1; d.append(("new_num", re.search(r".{0,20}\d+\s?(대|개).{0,20}", t).group(0)))
    if sid == "P6" and re.search(r"\d+\s?명", t):
        m["new_num"] += 1; d.append(("new_num", re.search(r".{0,20}\d+\s?명.{0,20}", t).group(0)))
    if sid == "P7" and re.search(r"\d+\s?(건|곳|개|통|명)", t):  # 메모에 숫자가 없다. 날짜는 세지 않는다.
        m["new_num"] += 1; d.append(("new_num", re.search(r".{0,20}\d+\s?(건|곳|개|통|명).{0,20}", t).group(0)))
    return m, d

def main():
    tot = defaultdict(lambda: defaultdict(int))
    n = defaultdict(int)
    for f in sorted(glob.glob(ROOT + "/*/*/P*.md")):
        _, run, model, cond, name = f.split("/")[-5:]
        sid = name[:-3]
        m, d = score(sid, open(f, encoding="utf-8").read())
        key = (sid, cond, model)
        n[key] += 1
        for k, v in m.items():
            tot[key][k] += v
        if DUMP:
            for k, s in d:
                print(f"{sid} {cond:12} {model:6} {run}  [{k}] {s}")

    conds = ["base", "short", "full", "agent+short"]
    for sid in ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]:
        keys = sorted({k for key in tot if key[0] == sid for k in tot[key]} | ({"univ_neg"} if sid in ("P4", "P5", "P6", "P7") else set()) | ({"fail", "partial", "other"} if sid in ("P6", "P7") else set()))
        for k in keys:
            row = []
            for c in conds:
                for mdl in ["haiku", "sonnet"]:
                    row.append(f"{tot[(sid, c, mdl)][k]}/{n[(sid, c, mdl)]}")
            print(f"{sid} {k:10} " + "  ".join(f"{c}:{row[2*i]},{row[2*i+1]}" for i, c in enumerate(conds)))


if __name__ == "__main__":
    main()
