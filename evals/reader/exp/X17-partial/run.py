"""X17. 저장된 X15, X16 응답을 다시 세고 원문에서 짝으로 지정한 두 표현을 추적한다."""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from probe import (
    HERE,
    READER,
    VERSIONS,
    X15,
    X16,
    budget,
    glyphs,
    intermittent,
    legacy,
    locate,
    old,
    outline,
    pair_state,
    read_pairs,
    route,
    skip_states,
    unit_pairs,
    unit_ranges,
)


def check(ok, where):
    if not ok:
        raise ValueError(f"기록 불일치 {where}")


def audit():
    refs = read_pairs()
    questions = {
        f.stem: json.loads(f.read_text())["questions"]
        for f in sorted((READER / "out/verified").glob("F*.json"))
    }
    check(len(questions) == 40 and all(len(qs) == 7 for qs in questions.values()), "원문, 문항 수")
    target = {
        (m, i, v)
        for m, qs in questions.items()
        for i, q in enumerate(qs, 1)
        if q["type"] == "who"
        for v in VERSIONS
    }
    check(set(refs) == target, "who 전수")
    answers = defaultdict(Counter)
    lengths = defaultdict(list)
    calibration = defaultdict(Counter)
    details, errors = [], []
    headings = defaultdict(Counter)
    for mid, qs in questions.items():
        gold = [q["answer"] for q in qs]
        check(all(g in "ABCD" and len(g) == 1 for g in gold), mid)
        cases = {}
        for v in VERSIONS:
            root = X16 if v == "bluf" else X15
            src = Path("texts") / v / "sonnet" / f"{mid}.md"
            text = (root / src).read_text()
            if v == "full-new":
                check(text == (X16 / src).read_text(), src)
            sections = list(outline(text))
            headings[v]["heading"] += bool(sections)
            headings[v]["with_label"] += bool(list(outline(text, True)))
            units = unit_ranges(text)
            views, saved = {}, {}
            for mode, raw, mask in legacy(text, mid, units):
                path = root / "views" / mode / v / f"{mid}.md"
                check(raw == path.read_text() == old.view(text, mode, mid), path)
                lengths[mode, v].append(len(raw))
                views[mode] = mask
                for reader, modes in old.READERS.items():
                    if mode not in modes:
                        continue
                    path = Path("degraded") / mode / v / reader / f"{mid}.json"
                    record = json.loads((root / path).read_text())
                    if v == "full-new":
                        check(record == json.loads((X16 / path).read_text()), path)
                    check(
                        record["gold"] == gold
                        and record["chars"] == len(raw)
                        and len(record["answers"]) == len(qs),
                        path,
                    )
                    outcomes = []
                    for i, (given, right) in enumerate(zip(record["answers"], gold), 1):
                        check(given in ("A", "B", "C", "D", "E"), path)
                        state = "ok" if given == right else "E" if given == "E" else "wrong"
                        answers[mode, v, reader][state] += 1
                        outcomes.append(state)
                        if state == "wrong":
                            errors.append((mid, i, v, mode, reader, given, right))
                    saved[mode, reader] = outcomes
            for index, q in enumerate(qs, 1):
                if q["type"] != "who":
                    continue
                pairs = [(locate(text, a), locate(text, b)) for a, b in refs[mid, index, v]]
                row = {"id": mid, "q": index, "version": v}
                for mode in ["full", "head", "scan", "skip"]:
                    row[mode] = pair_state(pairs, views[mode])
                    if mode != "full":
                        for reader in old.READERS:
                            calibration[mode, row[mode]][saved[mode, reader][index - 1]] += 1
                check(row["full"] == "both", (mid, v))
                for labels in (False, True):
                    scope = list(outline(text, labels))
                    suffix = " 및 단독 라벨" if labels else ""
                    visible = set().union(*(h for h, _ in scope))
                    row["소제목" + suffix] = pair_state(pairs, visible) if scope else "na"
                    section_hit = any(pair_state(pairs, set(section)) == "both" for _, section in scope)
                    row["한 절" + suffix] = ("both" if section_hit else "missing") if scope else "na"
                    for rule, role in [("문구 일치", False), ("담당, 역할 우선", True)]:
                        row[rule + suffix] = route(q["q"], text, scope, pairs, role)
                rows = glyphs(text)
                for n in [120, 250, 400]:
                    for across, key in [(False, "앞"), (True, "줄 앞")]:
                        row[f"{key} {n}자"] = pair_state(pairs, budget(rows, n, across))
                for name, states in intermittent(unit_pairs(pairs, units), len(units)):
                    check(abs(sum(states.values()) - 1) < 1e-9, name)
                    row[name] = states["both"]
                    row[name + " 짝 없음"] = states["unpaired"]
                within_scan = [i for line in rows for i in line if i in views["scan"]]
                cases[index, v] = (row, pairs, within_scan)
        for (index, v), (row, pairs, seen) in cases.items():
            common = min(len(cases[index, c][2]) for c in VERSIONS)
            row["같은 분량의 scan"] = pair_state(pairs, set(seen[:common]))
            row["scan 공통 분량"] = common
            details.append(row)
    return answers, lengths, calibration, headings, details, errors


def technical():
    data = json.loads((READER.parent / "results/it58-transfer/data.json").read_text())
    data = [r for r in data if r["arm"] in ("clarity", "guide")]
    texts = {(r["id"], r["model"], r["arm"]): r["text"] for r in data}
    check(len(texts) == len(data), "58차 중복")
    expected = {
        (f"T{i:02d}", model, arm)
        for i in range(1, 9)
        for model in ("sonnet", "haiku")
        for arm in ("clarity", "guide")
    }
    check(set(texts) == expected, "58차 글")
    result = []
    with (HERE / "technical.tsv").open(encoding="utf8") as stream:
        for entry in csv.DictReader(stream, delimiter="\t"):
            key = entry["id"], entry["model"], entry["arm"]
            text = texts.pop(key)
            first, second = [
                frozenset().union(*(locate(text, s) for s in entry[col].split("&")))
                for col in ("first", "second")
            ]
            check(first and second and first.isdisjoint(second), key)
            required = first | second
            units = unit_ranges(text)
            paired = unit_pairs([(first, second)], units)
            row = dict(zip(("id", "model", "arm"), key))
            row["단위 수"] = len(paired[0][0] | paired[0][1])
            row["독립 50%"] = 0.5 ** row["단위 수"]
            rows = glyphs(text)
            for n in (120, 250):
                for across, label in [(False, "앞"), (True, "줄 앞")]:
                    row[f"{label} {n}자"] = int(required <= budget(rows, n, across))
            removable = {
                max(locate(text, frag))
                for col in ("first", "second")
                for frag in entry[col].split("&")
                if frag.endswith("니다")
            }
            for across, label in [(False, "앞"), (True, "줄 앞")]:
                row[label + " 250자 끝글자 허용"] = int(required - removable <= budget(rows, 250, across))
                row[label + " 절반"] = int(required <= budget(rows, sum(map(len, rows)) // 2, across))
            for width in (40, 60, 100):
                wrapped = [
                    line[start : start + width] for line in rows for start in range(0, len(line), width)
                ]
                row[f"줄 앞 250자 {width}자씩 줄바꿈"] = int(required <= budget(wrapped, 250, True))
            titles = list(outline(text))
            row["소제목 있음"] = int(bool(titles))
            row["소제목만"] = int(required <= set().union(*(h for h, _ in titles)))
            # 빈 줄로 나눈 문단마다 첫 단위만 남긴다. 표는 머리행만 남을 수 있다.
            first_units = set()
            for part in re.finditer(r"(?:^|\n[ \t]*\n)(.+?)(?=\n[ \t]*\n|$)", text, flags=re.DOTALL):
                target = next((u for u in units if part.start(1) <= u.start < part.end(1)), None)
                if target:
                    first_units.update(target)
            row["문단 첫 단위"] = int(required <= first_units)
            result.append(row)
    check(not texts, "58차 누락")
    return result


def check_f12():
    """다른 단위의 위치는 그대로 두고 업무 문장에만 이름을 보탠다."""
    source = (X15 / "texts/full-new/sonnet/F12.md").read_text()
    target = "- 대상 중 표를 포함한 도서 6종의 표 잘림을 확인해야 한다."
    check(source.count(target) == 1, "F12 업무 줄")
    for name, line, occurrences in [
        ("원문", target, 1),
        ("이름을 반복한 글", "- 진도겸은 " + target[2:], 2),
    ]:
        text = source.replace(target, line)
        check(len(unit_ranges(text)) == len(unit_ranges(source)), "F12 단위 수")
        pairs = [
            (locate(text, f"진도겸@{i}"), locate(text, "표 잘림")) for i in range(1, occurrences + 1)
        ]
        units = unit_ranges(text)
        skip = next(mask for mode, _, mask in legacy(text, "F12", units) if mode == "skip")
        states = skip_states(unit_pairs(pairs, units), 0.5)
        yield (
            name,
            len(text),
            "둘 다" if pair_state(pairs, skip) == "both" else "업무만",
            f"{states['both']:.0%}",
            f"{states['unpaired']:.0%}",
            line.index("표 잘림") + len("표 잘림"),
        )


def report(result):
    answers, lengths, calibration, headings, details, errors = result
    lines = [
        "# X17 집계표",
        "",
        "저장된 응답을 다시 세고 원문에서 지정한 표현이 남는지 계산했다. [해석과 한계](README.md)에 대상, 분모와 계산 방법을 적었다.",
        "",
    ]

    def table(header, rows):
        def fmt(values):
            return "| " + " | ".join(map(str, values)) + " |"

        lines.extend([fmt(header), fmt(["---"] * len(header)), *map(fmt, rows), ""])

    def counts(c):
        return f"{c['ok']} / {c['E']} / {c['wrong']}"

    lines.extend(
        [
            "## 기존 모델 응답",
            "",
            "각 칸은 정답 수 / E 기록 수 / 다른 보기 오답 수다. 독자 모델과 판마다 280개다. X16에서 복사한 full-new는 한 번만 센다.",
            "",
        ]
    )
    table(
        ["방식", "모델", *VERSIONS],
        (
            (mode, reader, *(counts(answers[mode, v, reader]) for v in VERSIONS))
            for mode in old.MODES
            for reader, modes in old.READERS.items()
            if mode in modes
        ),
    )
    lines.extend(["모델 입력의 평균 글자 수다. X15는 아래 값의 소수점 이하를 버렸다.", ""])
    table(
        ["방식", *VERSIONS],
        ((mode, *(f"{mean(lengths[mode, v]):.3f}" for v in VERSIONS)) for mode in old.MODES),
    )
    lines.extend(
        [
            "## 담당자와 업무 표현이 함께 남은 문항 수",
            "",
            "판마다 23문항이다. head, scan, skip은 기존 입력을 썼다. 나머지는 노출할 위치만 새로 계산했다.",
            "",
        ]
    )

    def rows(v):
        return [r for r in details if r["version"] == v]

    measures = [
        "full",
        "head",
        "scan",
        "skip",
        "같은 분량의 scan",
        *(f"{name} {n}자" for n in [120, 250, 400] for name in ["앞", "줄 앞"]),
    ]
    table(
        ["방식", *VERSIONS],
        ((mode, *(sum(r[mode] == "both" for r in rows(v)) for v in VERSIONS)) for mode in measures),
    )
    common = [r["scan 공통 분량"] for r in rows("base")]
    lines.extend(
        [f"같은 분량의 scan은 문항별로 {min(common)}-{max(common)}자, 평균 {mean(common):.1f}자다.", ""]
    )
    lines.extend(
        [
            "## 소제목과 본문",
            "",
            "첫 두 행은 40편 중 제목이 있는 글 수다. 나머지는 23문항 중 제목이 있는 문항만 분모에 넣었다. ‘한 절’은 두 표현이 모두 있는 절이 적어도 하나 있는 문항 수다.",
            "",
        ]
    )
    table(
        ["대상", *VERSIONS],
        [
            ["소제목이 있는 글", *(f"{headings[v]['heading']}/40" for v in VERSIONS)],
            ["단독 라벨도 포함", *(f"{headings[v]['with_label']}/40" for v in VERSIONS)],
            *(
                [
                    mode,
                    *(
                        f"{sum(r[mode] == 'both' for r in rows(v))}/{sum(r[mode] != 'na' for r in rows(v))}"
                        for v in VERSIONS
                    ),
                ]
                for mode in ["소제목", "한 절", "소제목 및 단독 라벨", "한 절 및 단독 라벨"]
            ),
        ],
    )
    lines.extend(
        [
            "소제목 하나를 고른 결과다. 각 칸은 짝이 있는 절 / 다른 절 / 선택 보류다. 소제목이 없는 글은 제외했다.",
            "",
        ]
    )

    def navigation(mode, v):
        hist = Counter(r[mode] for r in rows(v))
        return f"{hist['both']} / {hist['miss']} / {hist['unresolved']}"

    table(
        ["찾는 방법", *VERSIONS],
        (
            (mode, *(navigation(mode, v) for v in VERSIONS))
            for mode in [
                "문구 일치",
                "담당, 역할 우선",
                "문구 일치 및 단독 라벨",
                "담당, 역할 우선 및 단독 라벨",
            ]
        ),
    )
    lines.extend(
        [
            "## 건너뛰는 위치가 달라질 때",
            "",
            "각 칸은 두 표현이 함께 남는 비율 / 업무 표현은 남고 그 짝은 사라지는 비율이다. 문항별 확률을 23문항에서 평균했다. 단위마다 독립적으로 읽을 확률과 두 가지 규칙적인 누락을 비교한다.",
            "",
        ]
    )

    def chance(mode, v):
        return f"{mean(r[mode] for r in rows(v)):.1%} / {mean(r[mode + ' 짝 없음'] for r in rows(v)):.1%}"

    table(
        ["방식", *VERSIONS],
        (
            (mode, *(chance(mode, v) for v in VERSIONS))
            for mode in ["독립 25%", "독립 50%", "독립 75%", "한 칸씩 건너뛰기", "연속 절반 누락"]
        ),
    )
    lines.extend(
        [
            "## 표현이 남은 경우와 모델 응답",
            "",
            "앞의 23문항에서 판 4개와 독자 모델 2개를 합쳤다. 각 칸은 정답 수 / E 기록 수 / 다른 보기 오답 수다. 같은 문항에서 반복한 응답이다.",
            "",
        ]
    )
    table(
        ["방식", "두 표현이 함께 남음", "업무만 남고 짝이 빠짐", "업무 표현이 빠짐"],
        (
            (mode, *(counts(calibration[mode, key]) for key in ["both", "unpaired", "no_task"]))
            for mode in ["head", "scan", "skip"]
        ),
    )
    lines.extend(
        [
            "## F12의 한 문장만 바꾼 경우",
            "",
            "소제목을 유지하고 업무 문장 앞에 ‘진도겸은 ’을 보탰다. X15와 똑같은 위치를 가린 결과와 각 단위를 독립적으로 50%씩 남겼을 때의 확률을 비교한다. 마지막 열은 목록 기호와 공백을 포함해 ‘표 잘림’의 끝이 그 줄의 몇 번째 글자인지를 나타낸다.",
            "",
        ]
    )
    table(
        ["글", "원문 글자 수", "X15 위치", "둘 다 남을 확률", "업무만 남을 확률", "줄에서의 위치"],
        check_f12(),
    )
    tech = technical()
    lines.extend(
        [
            "## 기술 설명의 두 표현",
            "",
            "58차의 각 사례에서 두 번째 문항과 관련된 표현을 두 곳씩 표시했다. 한 곳이라도 일부가 가려지면 세지 않았다. 소제목만 남긴 경우에는 소제목이 있는 글만 분모에 넣었다.",
            "",
        ]
    )

    def tech_counts(rows):
        h = sum(r["소제목 있음"] for r in rows)
        counts = [
            sum(r[mode] for r in rows) for mode in ["앞 120자", "앞 250자", "줄 앞 250자", "문단 첫 단위"]
        ]
        return [
            len(rows),
            *counts,
            f"{sum(r['소제목만'] for r in rows)}/{h}" if h else "없음",
            f"{mean(r['독립 50%'] for r in rows):.1%}",
        ]

    groups = [
        (f"{m}, {a}", [r for r in tech if r["arm"] == a and r["model"] == m])
        for m in ("sonnet", "haiku")
        for a in ("clarity", "guide")
    ]
    table(
        [
            "작성 모델, 지시",
            "글 수",
            "앞 120자",
            "앞 250자",
            "줄 앞 250자",
            "문단 첫 단위",
            "소제목만",
            "독립 50%",
        ],
        ([name, *tech_counts(group)] for name, group in [*groups, ("전체", tech)]),
    )
    lines.extend(
        [
            "분량과 줄바꿈을 바꿔 본 결과다. 끝글자 허용은 ‘니다’로 끝나는 표시에서 마지막 ‘다’만 없어도 센 경우다. 줄바꿈은 원래 각 줄을 지정한 길이에서 한 번씩 더 나눈다. 화면의 실제 너비를 재현하지 않는다.",
            "",
        ]
    )
    table(
        ["조건", "두 표현이 남은 글 / 32편"],
        (
            (key, sum(r[key] for r in tech))
            for key in (
                "앞 250자 끝글자 허용",
                "줄 앞 250자 끝글자 허용",
                "앞 절반",
                "줄 앞 절반",
                "줄 앞 250자 40자씩 줄바꿈",
                "줄 앞 250자 60자씩 줄바꿈",
                "줄 앞 250자 100자씩 줄바꿈",
            )
        ),
    )
    lines.extend(["## E를 제외한 오답 전부", ""])
    table(["메모", "문항", "판", "방식", "모델", "응답", "정답"], sorted(errors))
    return "\n".join(lines)


if __name__ == "__main__":
    result = audit()
    if sys.argv[1:] in (["--tsv"], ["--tech"]):
        rows = technical() if sys.argv[1] == "--tech" else result[4]
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    elif not sys.argv[1:]:
        print(report(result), end="")
    else:
        raise SystemExit("python3 run.py [--tsv|--tech]")
