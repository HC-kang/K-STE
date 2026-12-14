"""64-69차의 입력을 복원하고, 가린 검수표를 만들고, 저장된 판정을 집계한다."""

import argparse
import hashlib
import json
import runpy
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLAGS = sys.argv[1:] if __name__ == "__main__" else []
STUDIES = {"--split": 65, "--skill": 66, "--review": 67, "--grouped": 68, "--references": 69}
STUDY = next((number for flag, number in STUDIES.items() if flag in FLAGS), 64)
PROFILE = STUDY in (66, 69)
if STUDY == 65:
    HERE = HERE.parent / "it65-record"
elif STUDY == 66:
    HERE = HERE.parent / "it66-k6"
elif STUDY == 67:
    HERE = HERE.parent / "it67-review"
    REVIEW = runpy.run_path(str(HERE / "drafts.py"))
elif STUDY == 68:
    HERE = HERE.parent / "it68-input"
    GROUPED = runpy.run_path(str(HERE / "inputs.py"))
elif STUDY == 69:
    HERE = HERE.parent / "it69-references"
REPEATS = {64: 4, 65: 6, 66: 5, 67: 1, 68: 6, 69: 1}[STUDY]
PREVIOUS = HERE.parent / "it62-movies"
collector = runpy.run_path(str(PREVIOUS / "collect.py"))
MODELS = collector["MODELS"]
SYSTEM = collector["SYSTEM"]
ARMS = ("before", "after") if PROFILE else (("original", "grouped") if STUDY == 68 else ("five", "six"))


def load(path):
    return json.loads(path.read_text())


def save(path, data):
    with path.open("x") as out:
        out.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def inputs():
    if STUDY == 68:
        return {}, GROUPED["requests"]()
    old = load(PREVIOUS / "data.json")
    movie, why = old["questions"]
    questions = {"movie": movie, "why": why}
    if PROFILE:
        return runpy.run_path(str(HERE / "profile.py"))["inputs"](SYSTEM, questions)
    five = (HERE.parent / "it57-focus/guide.txt").read_text()
    extra = (HERE / "PREREG.md").read_text().split("```text\n", 1)[1].split("\n```", 1)[0]
    if five + "\n" != old["guide"] or "\n" in extra:
        raise ValueError("기존 지침이나 추가한 한 줄이 바뀌었다.")
    guides = {"five": five + "\n", "six": five + extra + "\n\n"}
    for case in load(HERE / "cases.json"):
        questions[case["id"]] = "독자와 질문 = " + case["question"] + "\n자료 =\n" + case["facts"]
    return guides, questions


def jobs(cli):
    if STUDY == 67:
        yield from REVIEW["jobs"](cli, SYSTEM, digest)
        return
    guides, questions = inputs()
    for i, case in enumerate(["movie"] * (REPEATS - 1) + list(questions)):
        for j, alias in enumerate(MODELS):
            pair = []
            for arm in ARMS if (i + j) % 2 == 0 else ARMS[::-1]:
                if STUDY == 68:
                    system = SYSTEM
                    prompt = questions[case][arm]
                elif PROFILE:
                    system = guides[arm + ("-rewrite" if case.startswith("S") else "")]
                    prompt = questions[case]
                else:
                    system = SYSTEM
                    prompt = guides[arm] + questions[case]
                row = {
                    "case": case, "repeat": i + 1 if case == "movie" else 1,
                    "alias": alias, "arm": arm, "input": digest(cli + system + prompt),
                }
                pair.append((row, prompt, system))
            yield pair


def validate(rows, cli):
    expected = [item for pair in jobs(cli) for item, _, _ in pair]
    versions = {}
    if len(rows) != len(expected):
        raise ValueError("응답 수가 다르다.")
    for row, fields in zip(rows, expected):
        metadata = {k: v for k, v in row.items() if k not in ("text", "model")}
        model = versions.setdefault(row["alias"], row["model"])
        if metadata != fields or not row["text"].strip() or model != row["model"] or row["alias"] not in model:
            raise ValueError(f"입력, 응답, 모델 버전을 확인한다. {fields}")


def collect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "data.json").exists():
        raise FileExistsError("이미 수집을 마친 폴더다.")
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()

    def run_pair(pair):
        answers = []
        for fields, prompt, system in pair:
            name = "{source}-{arm}" if STUDY == 67 else "{case}-{repeat}-{alias}-{arm}"
            path = folder / (name.format(**fields) + ".json")
            if not path.exists():
                answer = collector["ask"](fields["alias"], prompt, system)
                save(path, {**fields, **answer})
            row = load(path)
            if any(row[k] != v for k, v in fields.items()):
                raise ValueError(f"다른 입력이 있는 폴더다. {path}")
            answers.append(row)
        print(fields["case"], fields["repeat"], fields["alias"], flush=True)
        return answers

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = [row for pair in pool.map(run_pair, jobs(cli)) for row in pair]
    validate(rows, cli)
    base = "base_system" if PROFILE else "system"
    save(folder / "data.json", {"cli": cli, base: SYSTEM, "answers": rows})


def blind(data):
    if data["base_system" if PROFILE else "system"] != SYSTEM:
        raise ValueError("시스템 지침이 다르다.")
    rows = data["answers"]
    validate(rows, data["cli"])
    # 같은 답변이 여러 번 나와도 각 글의 번호는 고유해야 한다.
    order = sorted(range(len(rows)), key=lambda i: digest(f"it{STUDY}/{i}"))
    return {f"B{n:02}": rows[i] for n, i in enumerate(order, 1)}


def sheet(rows):
    if STUDY == 67:
        questions = {source: q for source, _, q, _, _ in REVIEW["drafts"]()}
    elif STUDY == 68:
        # 같은 원문으로 두 답을 검수한다. 후보의 편집 형태나 판 이름은 보이지 않는다.
        questions = {key: pair["original"].split("\n\n", 1)[1] for key, pair in inputs()[1].items()}
    else:
        questions = inputs()[1]
    return {
        key: {
            "case": row["case"], "question": questions[row.get("source", row["case"])],
            "text": row["text"], "findings": None,
        }
        for key, row in rows.items()
    }


def read_sheet(path, rows):
    marked = load(path)
    blank = sheet(rows)
    if marked.keys() != blank.keys():
        raise ValueError("검수할 글 번호가 다르다.")
    findings = {}
    for key, item in marked.items():
        findings[key] = item.pop("findings")
        blank[key].pop("findings")
        if item != blank[key]:
            raise ValueError(f"검수할 자료나 글이 바뀌었다. {key}")
    return findings


def decision(rows, findings):
    """각 차수의 사전 기준을 적용한다. 한 편을 여러 번 세지 않는다."""
    if STUDY == 69:
        return runpy.run_path(str(HERE / "profile.py"))["decision"](rows, findings)
    before, after = ARMS

    def passed(arm, cases, model=None, conclusion=False):
        return sum(
            findings[key] == "통과" or (conclusion and "A" not in findings[key])
            for key, row in rows.items()
            if row["arm"] == arm and row["case"] in cases and (not model or row["alias"] == model)
        )

    movie = {"movie"}
    rest = {row["case"] for row in rows.values()} - movie
    old, new = (passed(arm, movie) for arm in ARMS)
    answers = [passed(arm, movie, conclusion=True) for arm in ARMS]
    print("movie conclusions", *answers)
    print("movie all", old, new)
    ok = new >= 2 * REPEATS - 1
    if STUDY != 68:
        ok &= new >= old + 2
    ok &= all(passed(after, movie, m) >= passed(before, movie, m) for m in MODELS)
    if STUDY in (65, 66, 68):
        ok &= answers[1] == 2 * REPEATS
    if STUDY == 68:
        fixed = {"stable", "unknown", "fixed", "route"}
        ok &= passed(after, fixed, conclusion=True) == 8
        ok &= all("X" not in findings[k] for k, r in rows.items() if r["case"] == "only" and r["arm"] == after)
        ok &= new + passed(after, rest) >= old + passed(before, rest) + 2
    elif STUDY == 66:
        rewrites = {case for case in rest if case.startswith("S")}
        rest -= rewrites
        ok &= passed(after, rewrites) >= passed(before, rewrites)
        ok &= passed(after, {"mail"}) == 2
        print("rewrite", *(passed(arm, rewrites) for arm in ARMS))
    else:
        rest -= {"why"}
        ok &= passed(after, {"why"}) == 2
        fixed = {"stable", "unknown"} if STUDY == 64 else {"fixed", "route"}
        ok &= passed(after, fixed, conclusion=True) == 4
        if STUDY == 65:
            ok &= passed(after, {"only"}) == 2
    print("other", *(passed(arm, rest) for arm in ARMS))
    ok &= passed(after, rest) >= passed(before, rest)
    return ok


def graded(folder, ratings=None):
    path = folder / "data.json"
    rows = blind(load(path))
    if ratings:
        findings = read_sheet(ratings, rows)
    else:
        review = load(folder / "review.json")
        findings = review["findings"]
        if review["sha256"] != digest(path.read_text()) or findings.keys() != rows.keys():
            raise ValueError("검수한 글과 응답이 다르다.")
    for key, row in rows.items():
        issues = findings[key]
        allowed = {"R"} if row["case"].startswith("S") else {"A", "G", "X"}
        if issues != "통과" and (
            not isinstance(issues, dict) or not issues or set(issues) - allowed
            or not all(isinstance(value, str) and value.strip() for value in issues.values())
        ):
            raise ValueError(f"미검수 또는 근거 누락. {key}")
    return rows, findings


def compare(folder, ratings, second):
    """두 검수자가 같은 자료를 읽었는지 확인하고 합의 전에 갈린 판정을 찾는다."""
    if ratings and ratings.samefile(second):
        raise ValueError("서로 다른 두 검수표를 지정한다.")
    rows, a = graded(folder, ratings)
    other, b = graded(folder, second)
    if rows != other:
        raise ValueError("검수하는 동안 응답이 바뀌었다.")
    disagreements = 0
    passed = 0
    for key, row in rows.items():
        left, right = a[key], b[key]
        if left == right == "통과":
            passed += 1
            continue
        if "통과" in (left, right):
            disagreements += 1
            label = "통과 여부"
        elif left.keys() != right.keys():
            label = "오류 종류"
        elif left != right:
            label = "판정 근거 문구"
        else:
            continue
        print(key, row["case"], label, left, right)
    n = len(rows)
    print("통과 여부 일치", f"{n - disagreements}/{n}", f"{(n - disagreements) / n:.1%}")
    print("둘 다 통과", passed, "둘 다 수정", n - passed - disagreements, "통과 여부 불일치", disagreements)
    print("문구가 달라도 같은 뜻일 수 있다. 두 검수자가 따로 판정했는지는 확인하지 않는다.")


def report(folder, ratings=None):
    rows, findings = graded(folder, ratings)
    counts = Counter()
    for key, row in rows.items():
        issues = findings[key]
        if issues == "통과":
            counts[row["case"], row["alias"], row["arm"]] += 1
        else:
            print(key, row["case"], row["alias"], row.get("source", row["repeat"]), row["arm"], issues)
    if STUDY == 67:
        print(REVIEW["decision"](rows, findings))
        return counts
    for case in inputs()[1]:
        for model in MODELS:
            print(case, model, *(counts[case, model, arm] for arm in ARMS))
    print("PASS" if decision(rows, findings) else "HOLD")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--references", action="store_true", help="69차의 참고 자료 두 판을 대조한다.")
    group.add_argument("--grouped", action="store_true", help="68차의 질문과 자료 구성을 대조한다.")
    group.add_argument("--review", action="store_true", help="67차의 초안 검수를 대조한다.")
    group.add_argument("--skill", action="store_true", help="66차의 짧은판과 스킬을 쓴다.")
    group.add_argument("--split", action="store_true", help="65차 기록 분리 지침을 쓴다.")
    parser.add_argument("command", choices=["collect", "sheet", "report", "compare"])
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--ratings", type=Path, help="직접 채운 검수표를 집계한다.")
    parser.add_argument("--second", type=Path, help="두 번째 검수표와 판정을 대조한다.")
    args = parser.parse_args()
    if args.ratings and args.command not in ("report", "compare"):
        parser.error("--ratings는 report와 compare에서만 쓴다.")
    if (args.command == "compare") != bool(args.second):
        parser.error("compare를 쓸 때만 --second로 두 번째 검수표를 지정한다.")
    folder = args.dir or HERE
    if args.command == "collect":
        if not args.dir or folder.resolve() == HERE:
            parser.error("수집할 별도 폴더를 --dir로 지정한다.")
        collect(folder)
    elif args.command == "sheet":
        if not args.out:
            parser.error("비어 있는 검수표를 쓸 경로를 --out으로 지정한다.")
        save(args.out, sheet(blind(load(folder / "data.json"))))
    elif args.command == "compare":
        compare(folder, args.ratings, args.second)
    else:
        report(folder, args.ratings)
