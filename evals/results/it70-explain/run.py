"""70-91차 설치 비교. collect와 probe만 Claude Code를 실행한다."""

import argparse
import hashlib
import json
import re
import runpy
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent
ROOT = HERE.parents[2]
REVS = {"before": "1793bbe5"}
MODELS = ("haiku", "sonnet")
PREFIX = "k-ste 스킬을 사용해 아래 요청에 답해 줘.\n"
NAMED = "k-ste 스킬의 references/explain.md를 먼저 읽고 아래 요청에 답해 줘.\n"
ROUTE = (
    "자료로 새 기술 설명을 쓸 때는 k-ste 스킬의 `references/explain.md`를 읽는다. "
    "표현에 따라 조건이나 범위가 달라질 때는 같은 스킬의 `references/meaning.md`를 참고한다."
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")


# 번호별 폴더 이름 끝부분, 후보 커밋, 상시 지침을 함께 쓴 두 문제.
# None은 PR만 검수한 시험이다. 새 설명을 요청하거나 집계하지 않는다.
STUDIES = {
    70: ("explain", "20b1f7d5", ("ru", "binding")),
    71: ("conditions", "bc0b4be9", ("ledger", "loss")),
    72: ("routing", "8b3efa6b", ("median", "rate")),
    73: ("first", "bc240ffd", ("join", "version")),
    74: ("scope", "8bf5f80e", ("boundary", "units")),
    75: ("state", "cd0a8911", ("dict", "passes")),
    76: ("pr", "965b7cdd", ("cuts", "entry")),
    77: ("heading", "a52d9264", None),
    78: ("target", "cfbb256d", ("count", "counter")),
    79: ("evidence", "c590eada", None),
    80: ("only", "1b9b0179", None),
    81: ("copy", "93f619ec", None),
    82: ("topic", "2b8092a3", None),
    83: ("pair", "9f004e31", None),
    84: ("format", "a2b5318a", None),
    85: ("retain", "6e873f3c", None),
    86: ("title", "9a8fdb2c", None),
    87: ("body", "f74159e8", None),
    88: ("subject", "127e7363", ("count", "counter")),
    89: ("preserve", "0af4b0b9", ("count", "counter")),
    90: ("reference", "eb573466", ("count", "counter")),
    91: ("focusref", "8785b896", ("count", "counter")),
}
EXTRA = {76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89}


def select_study(number, *, extra=False):
    """시험별 후보판, 자료, 가린 번호를 선택한다."""
    global HERE, CASES, SALT, REMINDER, DIRECT
    name, rev, topics = STUDIES[number]
    DIRECT = number in (90, 91)
    if not extra and topics is None:
        raise ValueError(f"{number}차는 별도 PR만 검수했다.")
    if extra and number not in EXTRA:
        raise ValueError(f"{number}차는 별도 PR이 없다.")
    HERE = RESULTS / f"it{number}-{name}"
    REVS["after"] = rev
    SALT = f"k-ste-{number}"
    if extra:
        CASES = load(HERE / "pr.json")
        HERE = HERE / "extra"
        REMINDER = ()
        SALT += "-extra"
    else:
        CASES = load(HERE / "cases.json")
        REMINDER = (*topics, "partition", "edit")


select_study(70)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


@cache
def package(rev):
    prefix = "skills/k-ste/"
    files = git("ls-tree", "-r", "--name-only", rev, prefix).splitlines()
    if len(files) != 6:
        raise ValueError("스킬을 구성하는 여섯 파일이 필요하다.")
    return {f[len(prefix) :]: git("show", f"{rev}:{f}") for f in files}


@cache
def instructions():
    text = git("show", "1793bbe5:prompts/system-prompt.md")
    short = text.split("<!-- short:start -->")[1].split("<!-- short:end -->")[0].strip()
    return short + "\n\n" + ROUTE + "\n"


def jobs():
    core = [name for name, c in CASES.items() if not c.get("reminder_only")]
    for setup, names in (("skill", core), ("reminder", REMINDER)):
        for i, name in enumerate(names):
            for j, alias in enumerate(MODELS):
                for arm in REVS if (i + j) % 2 == 0 else reversed(REVS):
                    yield setup, name, alias, arm


def request(case):
    if "request" in case:
        return PREFIX + case["request"]
    return PREFIX + case["question"] + "\n\n자료\n" + case["facts"]


def inputs(job):
    setup, name, alias, arm = job
    extra = instructions() if setup == "reminder" else ""
    case = CASES[name]
    prompt = request(case)
    if DIRECT and setup == "skill" and "need" in case:
        prompt = NAMED + prompt.removeprefix(PREFIX)
    return alias, prompt, package(REVS[arm]), extra


def trace(events, root, files):
    """설치한 파일의 첫 제목이 도구의 성공 응답에 있을 때만 읽었다고 센다."""
    init = result = None
    calls, returned = {}, {}
    body = files["SKILL.md"].split("---", 2)[2].strip()
    supplied = False
    for event in events:
        if event.get("subtype") == "init":
            init = event
        elif event["type"] == "result":
            result = event
        elif event["type"] in ("user", "assistant"):
            for part in event["message"]["content"]:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "text" and event["type"] == "user":
                    supplied |= body in part["text"] and str(root) in part["text"]
                if part.get("type") == "tool_use":
                    arg = part["input"]
                    if part["name"] == "Skill" and arg.get("skill") == "k-ste":
                        calls[part["id"]] = "k-ste"
                    if part["name"] == "Read":
                        path = (root.parents[2] / arg["file_path"]).resolve()
                        if path.is_relative_to(root):
                            name = path.relative_to(root).as_posix()
                            if name in files:
                                calls[part["id"]] = name
                if part.get("type") == "tool_result" and not part.get("is_error"):
                    returned[part["tool_use_id"]] = str(part.get("content", ""))
    if (
        not init
        or "k-ste" not in init["skills"]
        or init["mcp_servers"]
        or set(init["tools"]) != {"Skill", "Read"}
    ):
        raise ValueError("실험용 스킬이나 도구 설정이 다르다.")
    if not result or result["is_error"] or not result.get("result", "").strip():
        raise RuntimeError("완성된 답변이 없다.")
    reads = set()
    active = False
    for key, name in calls.items():
        content = returned.get(key, "")
        if name == "k-ste":
            active |= "Launching skill: k-ste" in content
        elif files[name].splitlines()[0] in content:
            reads.add(name)
    return {
        "model": init["model"],
        "active": active,
        "body": supplied,
        "read": sorted(reads),
        "text": result["result"],
    }


def write_one(alias, prompt, files, extra):
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder).resolve()
        root = work / ".claude/skills/k-ste"
        (root / "references").mkdir(parents=True)
        for relative, content in files.items():
            (root / relative).write_text(content, encoding="utf-8")
        if extra:
            (work / "CLAUDE.md").write_text(extra, encoding="utf-8")
        stream = subprocess.check_output(
            [
                "claude",
                "-p",
                prompt,
                "--model",
                alias,
                "--setting-sources",
                "project",
                "--strict-mcp-config",
                "--tools",
                "Skill,Read",
                "--allowedTools",
                "Skill Read",
                "--no-session-persistence",
                "--output-format",
                "stream-json",
                "--verbose",
            ],
            cwd=work,
            # 호출자가 표준 입력에 붙인 내용이 모델 요청 뒤에 합쳐지지 않게 한다.
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=200,
        )
        return trace(map(json.loads, stream.splitlines()), root, files)


def cached(folder, cli, job, args, run):
    path = folder / ("-".join(job) + ".json")
    tag = digest([cli, job, args])
    if not path.exists():
        for attempt in range(3):
            try:
                outcome = run(*args)
                break
            except (subprocess.SubprocessError, RuntimeError, json.JSONDecodeError):
                if attempt == 2:
                    raise
        save(path, {"job": job, "input": tag, "retries": attempt, **outcome})
    row = load(path)
    if tuple(row["job"]) != tuple(job) or row["input"] != tag:
        raise ValueError(f"실험 조건이 달라졌다. {path}")
    return row


def collect(folder):
    folder.mkdir(exist_ok=True, parents=True)
    if (folder / "data.json").exists():
        raise FileExistsError("새 실험 폴더가 필요하다.")
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()
    for rev in REVS.values():
        package(rev)
    instructions()

    def run(job):
        return cached(folder, cli, job, inputs(job), write_one)

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run, jobs()))
    save(folder / "data.json", {"cli": cli, "rows": rows})


def rows_for(folder):
    data = load(folder / "data.json")
    versions = {}
    for job, row in zip(jobs(), data["rows"], strict=True):
        if tuple(row["job"]) != job or row["input"] != digest(
            [data["cli"], job, inputs(job)]
        ):
            raise ValueError("호출 목록 또는 입력이 다르다.")
        if versions.setdefault(job[2], row["model"]) != row["model"]:
            raise ValueError("모델 버전이 달라졌다.")
        if not row["text"].strip() or row["retries"] not in range(3):
            raise ValueError("답변 또는 재시도 횟수가 잘못됐다.")
        if not set(row["read"]).issubset(package(REVS[job[3]])):
            raise ValueError("등록하지 않은 파일이다.")
    return data["rows"]


def blind(rows):
    order = sorted(rows, key=lambda r: digest([SALT, r["job"]]))
    return {f"{n:02d}": r for n, r in enumerate(order, 1)}


def sheet(rows):
    texts = {}
    for number, row in blind(rows).items():
        name = row["job"][1]
        texts[number] = {"case": name, "text": row["text"]}
    rubrics = {
        k: {
            field: v
            for field, v in c.items()
            if field not in {"source", "probe", "choices", "answer", "reminder_only"}
        }
        for k, c in CASES.items()
    }
    return {"rubrics": rubrics, "texts": texts}


def questions(rows):
    """본문만 전달한다. 정답 키, 원 질문, 원자료와 작성 조건은 전달하지 않는다."""
    samples = [
        row
        for row in rows
        if row["job"][0] == "skill" and "probe" in CASES[row["job"][1]]
    ]
    variants = [(r["job"][1:], r["text"]) for r in samples]
    variants += [
        ([name, "none"], "")
        for name, c in CASES.items()
        if "probe" in c and not c.get("reminder_only")
    ]
    for job, passage in sorted(variants, key=lambda pair: digest(pair[0])):
        case = CASES[job[0]]
        options = "\n".join(f"{i}. {s}" for i, s in enumerate(case["choices"], 1))
        intro = "다음 글을 바탕으로 " if passage else ""
        task = intro + "질문에 답해 줘. 정답 번호 하나만 써 줘."
        text = f"\n\n글\n{passage}" if passage else ""
        yield job, ("haiku", f"{task}{text}\n\n질문\n{case['probe']}\n{options}")


def probe(folder, rows):
    path = folder / "probe.json"
    if path.exists():
        raise FileExistsError("다른 폴더를 쓴다.")
    dest = folder / "read"
    dest.mkdir(exist_ok=True)
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()
    ask = runpy.run_path(str(RESULTS / "it62-movies/collect.py"))["ask"]

    def read_one(alias, prompt):
        try:
            return ask(alias, prompt)
        except ValueError as exc:
            if not str(exc).startswith("답변이 비어 있거나"):
                raise
            raise RuntimeError("독자 답변을 받지 못했다.") from exc

    def run(item):
        job, args = item
        return cached(dest, cli, job, args, read_one)

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run, questions(rows)))
    save(path, {"cli": cli, "rows": results})


def quiz_results(folder, rows):
    record = load(folder / "probe.json")
    scores = {}
    for (job, args), row in zip(questions(rows), record["rows"], strict=True):
        if job != row["job"] or digest([record["cli"], job, args]) != row["input"]:
            raise ValueError("다른 글로 비교했다.")
        if row["retries"] not in range(3) or row["model"] != record["rows"][0]["model"]:
            raise ValueError("독자 모델이나 재시도 횟수를 확인한다.")
        answer = str(CASES[job[0]]["answer"])
        scores[tuple(job)] = row["text"].strip() == answer
    return scores


def first_choices(folder):
    """형식을 벗어난 응답은 사전 점수에서 계속 오답이다. 첫 선택은 별도로 센다."""
    groups = {}
    for row in load(folder / "probe.json")["rows"]:
        name, *_, arm = row["job"]
        group = groups.setdefault(arm, {"invalid": 0, "correct": 0, "misses": []})
        text = row["text"].strip()
        group["invalid"] += text not in ("1", "2", "3", "4")
        line = text.splitlines()[0].replace("**", "").strip()
        choice = re.match(r"^(?:(?:정답|답):\s*)?([1-4])(?=번|[. :]|$)", line)
        if choice and int(choice[1]) == CASES[name]["answer"]:
            group["correct"] += 1
        else:
            group["misses"].append(row["job"])
    return groups


def validate(rows, ratings):
    if set(ratings) != set(blind(rows)):
        raise ValueError("검수 번호가 다르다.")
    for n, row in blind(rows).items():
        pair = ratings[n]
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or not all(isinstance(s, str) for s in pair)
        ):
            raise ValueError(f"{n}번은 [판정, 근거]를 적는다.")
        mark, reason = pair
        if "need" in CASES[row["job"][1]]:
            flags = mark[2:]
            valid = (
                len(mark) >= 2
                and set(mark[:2]) <= set("DIM")
                and flags == "".join(f for f in "AGX" if f in flags)
            )
        else:
            valid = mark in ("ok", "R")
        if not valid or (mark not in ("DD", "ok") and not reason.strip()):
            raise ValueError(f"{n}번의 판정 또는 근거를 확인한다.")


def conflicts(rows, a, b):
    validate(rows, a)
    validate(rows, b)
    return {n for n in a if a[n][0] != b[n][0]}


def resolve(rows, a, b, decisions):
    if set(decisions) != conflicts(rows, a, b):
        raise ValueError("두 판정이 다른 곳만 근거와 함께 조정한다.")
    result = dict(a)
    for n, value in decisions.items():
        if not value[1].strip():
            raise ValueError("조정한 근거가 필요하다.")
        result[n] = value
    validate(rows, result)
    return result


def metrics(rows, ratings, quiz):
    results = {}
    for setup in ("skill", "reminder"):
        for arm in REVS:
            data = [
                (r, ratings[n][0])
                for n, r in blind(rows).items()
                if r["job"][0] == setup and r["job"][3] == arm
            ]
            tech = [(r, m) for r, m in data if "need" in CASES[r["job"][1]]]
            other = [(r, m) for r, m in data if "need" not in CASES[r["job"][1]]]
            tally = {
                "active": sum(r["active"] and r["body"] for r, _ in data),
                "explain": sum("references/explain.md" in r["read"] for r, _ in tech),
                "wrong_route": sum(
                    "references/explain.md" in r["read"] for r, _ in other
                ),
                "rewrite": sum(
                    "references/rewrite.md" in r["read"]
                    for r, _ in other
                    if r["job"][1] in ("edit", "advice")
                ),
                "AG": sum("A" in m or "G" in m for _, m in tech),
                "X": sum("X" in m for _, m in tech),
                "D": sum(m[:2].count("D") for _, m in tech),
                "I": sum(m[:2].count("I") for _, m in tech),
                "M": sum(m[:2].count("M") for _, m in tech),
                "pass": sum(m == "DD" for _, m in tech),
                "R": sum(m == "R" for _, m in other),
            }
            if setup == "skill":
                tally["quiz"] = sum(quiz[tuple(r["job"][1:])] for r, _ in tech)
            results[f"{setup}-{arm}"] = tally
    return results


def thresholds(totals):
    before, after = (totals[f"skill-{arm}"] for arm in REVS)
    prior, current = (totals[f"reminder-{arm}"] for arm in REVS)
    route = (
        after["explain"] >= max(16, before["explain"] + 10)
        and not after["wrong_route"]
        and after["rewrite"] >= before["rewrite"]
    )
    if DIRECT:
        route = (
            before["explain"] == after["explain"] == 20
            and not any(row["wrong_route"] for row in totals.values())
            and after["rewrite"] >= before["rewrite"]
        )
    stable = all(after[k] <= before[k] for k in ("AG", "M", "X", "R")) and all(
        current[k] <= prior[k] for k in ("AG", "R")
    )
    direct = after["D"] - before["D"]
    complete = after["pass"] - before["pass"]
    gain = direct >= 0 and complete >= 0 and (direct >= 3 or complete >= 2)
    return {"route": route, "stable": stable, "gain": gain}


def report(folder, rows, check=False):
    a, b, decisions = [
        load(folder / f"{s}.json") for s in ("first", "second", "decisions")
    ]
    agreed = resolve(rows, a, b, decisions)
    if not any("need" in c for c in CASES.values()):
        result = {"disputes": sorted(decisions)}
        for key, ratings in (("first", a), ("second", b), ("resolved", agreed)):
            result[key] = {
                arm: [
                    n
                    for n, row in blind(rows).items()
                    if row["job"][-1] == arm and ratings[n][0] == "R"
                ]
                for arm in REVS
            }
        return output(folder, rows, result, 0, check)
    quiz = quiz_results(folder, rows)
    result = {
        "disputes": sorted(decisions),
        "none": sum(v for k, v in quiz.items() if k[-1] == "none"),
        "exploratory": first_choices(folder),
    }
    for key, ratings in (("first", a), ("second", b), ("resolved", agreed)):
        totals = metrics(rows, ratings, quiz)
        result[key] = dict(totals, **thresholds(totals))
    output(folder, rows, result, len(quiz), check)


def output(folder, rows, result, probe_count, check):
    if check:
        if result != load(folder / "summary.json"):
            raise ValueError("집계가 공개 결과와 다르다.")
        print(
            f"OK {len(rows)} replies, {probe_count} probes, "
            f"{len(result['disputes'])} disagreements"
        )
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


def verify_registration():
    """요청에 보내지 않은 정답과 검수 기준도 후보 커밋과 대조한다."""
    if DIRECT:
        old, new = (package(rev) for rev in REVS.values())
        if {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)} != {
            "references/explain.md"
        }:
            raise ValueError("설명 파일만 바뀐 후보가 아니다.")
    extra = HERE.name == "extra"
    study = HERE.parent if extra else HERE
    names = ["PREREG.md", "pr.json" if extra else "cases.json"]
    if DIRECT:
        names.extend(("check-facts.sh", "observed.txt"))
    for name in names:
        path = study / name
        original = git("show", f"{REVS['after']}:{path.relative_to(ROOT).as_posix()}")
        if path.read_text(encoding="utf-8") != original:
            raise ValueError(f"{path.relative_to(ROOT)}의 사전 등록 내용이 다르다.")


def verify_examples(path):
    """별도 예제가 기록한 요청과 해당 판의 스킬을 대조하되 채점에는 넣지 않는다."""
    record = load(path)
    files = package(record["skill"])
    checked = 0
    for trial in record["trials"]:
        for alias, row in zip(MODELS, trial["answers"], strict=True):
            job = [trial.get("type", "ledger"), alias]
            args = alias, trial["request"], files, ""
            if job != row["job"] or row["input"] != digest([record["cli"], job, args]):
                raise ValueError(f"{path.name}의 요청 또는 스킬이 다르다.")
            checked += 1
    print(f"{path.relative_to(ROOT)} OK {checked} inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("collect", "sheet", "compare", "probe", "verify", "report")
    )
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--all", action="store_true", help="기록한 모든 시험 대조")
    for number, (name, _, topics) in STUDIES.items():
        if topics and number != 70:
            options.add_argument(
                f"--{name}",
                action="store_const",
                const=number,
                dest="study",
                help=f"{number}차의 후보와 문제 사용",
            )
        if number in EXTRA:
            options.add_argument(
                f"--{name}-extra",
                action="store_const",
                const=number,
                dest="extra",
                help=f"{number}차의 별도 PR만 사용",
            )
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--ratings", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    args = parser.parse_args()
    if args.all:
        if args.action != "verify" or args.dir or args.out or args.ratings:
            parser.error("--all은 공개 기록을 대조하는 verify에만 사용한다.")
        for number, (_, _, topics) in STUDIES.items():
            for extra in (True, False):
                if (extra and number not in EXTRA) or (not extra and not topics):
                    continue
                select_study(number, extra=extra)
                print(HERE.relative_to(RESULTS), end=" ")
                verify_registration()
                report(HERE, rows_for(HERE), check=True)
        verify_examples(ROOT / "examples/read-committed/answers.json")
        verify_examples(ROOT / "examples/read-committed/installed.json")
        verify_examples(RESULTS / "it85-retain/memo.json")
        verify_examples(RESULTS / "it90-reference/ledger.json")
        return
    if args.extra:
        if args.action == "probe":
            parser.error("추가 PR 시험에는 독자 문제가 없다.")
        select_study(args.extra, extra=True)
    else:
        select_study(args.study or 70)
    if args.dir is None:
        if args.action in ("collect", "probe"):
            parser.error("외부 실행은 --dir로 실험 폴더를 지정한다.")
        args.dir = HERE
    if args.action == "verify" or (DIRECT and args.action in ("collect", "probe")):
        verify_registration()
    if args.action == "collect":
        collect(args.dir)
        return
    rows = rows_for(args.dir)
    if args.action == "sheet":
        if not args.out:
            parser.error("sheet에는 --out이 필요하다.")
        save(args.out, sheet(rows))
    elif args.action == "compare":
        files = args.ratings or [args.dir / "first.json", args.dir / "second.json"]
        a, b = map(load, files)
        disputed = sorted(conflicts(rows, a, b))
        print(f"{len(rows)}편 중 판정이 다른 글 {len(disputed)}편")
        for n in disputed:
            print(n, *a[n], "/", *b[n])
    elif args.action == "probe":
        probe(args.dir, rows)
    else:
        report(args.dir, rows, args.action == "verify")


if __name__ == "__main__":
    main()
