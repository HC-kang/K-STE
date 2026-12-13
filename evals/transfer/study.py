"""응답을 전송하지 않는 읽기 시험. Python 표준 라이브러리만 쓴다."""

import argparse
import hashlib
import json
import re
import statistics
from pathlib import Path

from measure import ROOT, load_cases, score

TRIAL = ROOT.parent / "results" / "it58-transfer" / "data.json"
DEFAULT = ("clarity", "guide")
CASES = load_cases()
FORMS = "ABCD"


def select(rows, model, arms):
    if arms[0] == arms[1]:
        raise ValueError("다른 두 조건을 지정한다.")
    result = {}
    for sid, case in CASES.items():
        pair = []
        for arm in arms:
            texts = [r["text"] for r in rows if (r["id"], r["model"], r["arm"]) == (sid, model, arm)]
            if len(texts) != 1 or not texts[0].strip():
                raise ValueError(f"{sid} {model} {arm} 글 누락 또는 중복")
            pair.append(texts[0])
        result[sid] = (pair, case["questions"])
    return result


def custom(rows):
    """한 팀이 정한 자료와 두 글을 묶는다. 출처, 정답, 다른 글은 독자에게 보내지 않는다."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("사례를 한 개 이상 배열에 넣는다.")
    data = {}
    for n, case in enumerate(rows, 1):
        if not isinstance(case, dict) or not all(
            isinstance(case.get(k), str) and case[k].strip() for k in ("id", "source", "before", "after")
        ):
            raise ValueError(f"{n}번째 사례의 id, source, before, after를 확인한다.")
        sid = case["id"]
        if not re.fullmatch(r"[가-힣a-zA-Z0-9_-]+", sid) or sid in data or sid == "전체":
            raise ValueError(f"{n}번째 사례의 id가 잘못됐거나 중복됐다.")
        qs = case.get("questions")
        if not isinstance(qs, list) or len(qs) != 4:
            raise ValueError(f"{sid}에 질문 네 개를 넣는다.")
        for q in qs:
            if (
                not isinstance(q, list)
                or len(q) != 4
                or not all(isinstance(x, str) and x.strip() for x in q)
                or q[1].strip() == q[2].strip()
                or q[3] not in ("A", "B", "C")
            ):
                raise ValueError(f"{sid}의 질문, 두 보기, 정답을 확인한다.")
        if sum(q[3] == "C" for q in qs) != 1:
            raise ValueError(f"{sid}에서 정답이 C인 질문은 한 개여야 한다.")
        data[sid] = ([case["before"], case["after"]], qs)
    return data


def plan(form, cases=CASES):
    # A와 B는 같은 순서에 서로 다른 판을 놓는다. C와 D는 순서를 뒤집는다.
    order = [(sid, (i + FORMS.index(form)) % 2) for i, sid in enumerate(cases)]
    return order if form in "AB" else order[::-1]


def survey(data, form, run):
    items = []
    for n, (sid, variant) in enumerate(plan(form, data), 1):
        pair, qs = data[sid]
        items.append({"title": f"글 {n}", "text": pair[variant], "questions": [q[:3] for q in qs]})
    payload = json.dumps({"run": run, "form": form, "items": items}, ensure_ascii=False)
    template = (ROOT / "lab.html").read_text()
    prefix, tail = template.split('<script type="application/json" id="packet">\n')
    suffix = tail.split("\n</script>", 1)[1]
    prefix = re.sub(r"<title>.*?</title>", "<title>기술 설명 읽기</title>", prefix)
    return (
        prefix.replace("K-STE 읽기 실습", "기술 설명 읽기")
        + '<script type="application/json" id="packet">\n'
        + payload.replace("<", r"\u003c")
        + "\n</script>"
        + suffix
    )


def parse(code, run, cases=CASES):
    if code.count(".") != len(cases) + 1:
        raise ValueError("응답 코드 형식 오류")
    tag, form, *blocks = code.split(".")
    if tag != run or form not in list(FORMS if len(cases) > 1 else "AB"):
        raise ValueError("시험 번호, 질문지, 응답 수 오류")
    for (sid, variant), block in zip(plan(form, cases), blocks):
        if not re.fullmatch(r"[ABC]{4}-[1-9][0-9]{0,11}", block):
            raise ValueError(f"{sid} 응답 오류")
        answers, ms = block.split("-")
        yield dict(
            form=form, sid=sid, variant=variant, answers=answers, ms=int(ms), **score(cases[sid], answers)
        )


def analyze(lines, run, arms, cases=CASES):
    codes = [line.strip() for line in lines if line.strip()]
    if not codes or len(set(codes)) != len(codes):
        raise ValueError("응답이 없거나 중복된 코드가 있다.")
    rows = []
    for number, code in enumerate(codes, 1):
        try:
            rows.extend(parse(code, run, cases))
        except ValueError as error:
            raise ValueError(f"응답 {number}번, {error}") from error
    forms = FORMS if len(cases) > 1 else "AB"
    print("질문지별 독자 수", {f: sum(r["form"] == f for r in rows) // len(cases) for f in forms})
    print("사례 판 글수 정답/응답수 오답 유보 근거밖판단 모두정답 전체초중앙값 모두맞힌글의초중앙값")
    for sid in [*cases, "전체"]:
        for i, arm in enumerate(arms):
            sample = [r for r in rows if r["variant"] == i and sid in (r["sid"], "전체")]
            times = [r["ms"] / 1000 for r in sample if r["perfect"]]
            all_times = [r["ms"] / 1000 for r in sample]
            print(
                sid,
                arm,
                len(sample),
                f"{sum(r['correct'] for r in sample)}/{4 * len(sample)}",
                *(sum(r[k] for r in sample) for k in ("wrong", "withheld", "unsupported", "perfect")),
                round(statistics.median(all_times), 1) if all_times else "-",
                round(statistics.median(times), 1) if times else "-",
            )
        if sid != "전체":
            for number, question in enumerate(cases[sid]["questions"]):
                counts = [
                    [
                        sum(
                            r["answers"][number] == a
                            for r in rows
                            if r["variant"] == i and r["sid"] == sid
                        )
                        for a in "ABC"
                    ]
                    for i in (0, 1)
                ]
                print(f"  {number + 1}번 정답 {question[3]}, 판별 A/B/C", *counts)


def study_id(model, arms, data):
    # 채점기를 보수해도 같은 질문지의 응답은 읽을 수 있도록 시험 내용만 식별한다.
    inputs = [model, arms, data, {f: plan(f, data) for f in FORMS}]
    return hashlib.sha256(json.dumps(inputs).encode() + (ROOT / "lab.html").read_bytes()).hexdigest()[:12]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["make", "score"])
    p.add_argument("path", type=Path, help="만들 폴더 또는 응답 코드 파일")
    p.add_argument("--model", choices=["sonnet", "haiku"])
    p.add_argument("--pairs", type=Path, help="직접 작성한 글과 문항이 들어 있는 JSON 파일")
    args = p.parse_args()
    if args.pairs:
        if args.model:
            p.error("--pairs와 --model은 함께 쓸 수 없다.")
        source = json.loads(args.pairs.read_text(encoding="utf-8"))
        data = custom(source)
        cases = {case["id"]: case for case in source}
        arms = ("원문", "수정본")
        tag = study_id([case["source"] for case in source], arms, data)
    else:
        model = args.model or "sonnet"
        cases, arms = CASES, DEFAULT
        data = select(json.loads(TRIAL.read_text()), model, arms)
        tag = study_id(model, arms, data)
    if args.action == "make":
        args.path.mkdir(parents=True, exist_ok=False)
        for form in FORMS if len(data) > 1 else "AB":
            (args.path / (form + ".html")).write_text(survey(data, form, tag), encoding="utf-8")
        print(tag, args.path)
    else:
        analyze(args.path.read_text().splitlines(), tag, arms, cases)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from error
