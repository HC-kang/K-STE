"""한 조건만 바꾼 자료에서 답과 근거를 직접 검수한다. collect만 모델을 쓴다."""

import argparse
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCOPE = __name__ == "__main__" and "--scope" in sys.argv[1:]
INSTALL = __name__ == "__main__" and "--install" in sys.argv[1:]
HERE = Path(__file__).resolve().parent
if SCOPE:
    HERE = HERE.parent / "it60-scope"
elif INSTALL:
    HERE = HERE.parent / "it61-install"
EVALS = HERE.parents[1]
CASES = {c["id"]: c for c in json.loads((HERE / "cases.json").read_text())}
IDS = [f"{n}{v}" for n in CASES for v in "ab"]
MODELS = ["sonnet", "haiku"]
PAIRS = ["full", "combined"] if SCOPE else ["short", "full", "combined"]
if INSTALL:
    PAIRS = ["combined"]
REWRITES = ["S5", "S6", "S7", "S58"]
BASE = "70285f2dd678a4ee2c171dd0a4c28f21a4fa91bd"
SKILL = "skills/k-ste/SKILL.md"
PROMPT = "prompts/system-prompt.md"
REWRITE = "skills/k-ste/references/rewrite.md"


def systems(reader):
    # 현재 작업 트리에 의존하지 않고 기준 커밋에서 두 판을 복원한다.
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name in (SKILL, PROMPT, REWRITE):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=HERE))
        result = {}
        for rev in ("old", "new"):
            if rev == "new":
                subprocess.run(["git", "apply", str(HERE / "candidate.patch")], cwd=root, check=True)
            text = (root / PROMPT).read_text()
            for mode in ("short", "full"):
                block = text.split(f"<!-- {mode}:start -->")[1].split(f"<!-- {mode}:end -->")[0]
                result[f"{mode}-{rev}"] = reader.BASE_SYS + "\n\n" + block.strip()
            combo = (
                result[f"short-{rev}"] + "\n\n" + (root / SKILL).read_text().split("---", 2)[2].strip()
            )
            result[f"combined-{rev}"] = combo
            result[f"combined-{rev}-rewrite"] = combo + "\n\n" + (root / REWRITE).read_text()
        return result


def jobs():
    for j, mode in enumerate(PAIRS):
        for i, sid in enumerate([*IDS, *REWRITES]):
            for k, model in enumerate(MODELS):
                for rev in ("old", "new") if (i + k + j) % 2 == 0 else ("new", "old"):
                    yield sid, model, f"{mode}-{rev}"


def prompt(sid):
    if sid in REWRITES:
        return (EVALS / "scenarios" / f"{sid}.txt").read_text().strip()
    case = CASES[sid[:-1]]
    source = "\n".join("- " + f for f in case["facts"])
    if SCOPE:
        return case["question"]["ab".index(sid[-1])] + "\n아래 사실만 근거로 써 줘.\n" + source
    if source.count("{}") != 1:
        raise ValueError(sid)
    return (
        case["question"]
        + "\n아래 사실만 근거로 써 줘.\n"
        + source.format(case["change"]["ab".index(sid[-1])])
    )


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sha(data):
    return hashlib.sha256(data.encode()).hexdigest()


def inputs():
    sys.path.insert(0, str(EVALS / "reader"))
    import reader

    params = systems(reader)
    content = [
        params,
        CASES,
        [prompt(s) for s in IDS + REWRITES],
        list(jobs()),
        (HERE / "PREREG.md").read_text(),
    ]
    return reader, params, sha(dump(content))


def collect(cache):
    reader, params, digest = inputs()
    cache.mkdir(parents=True, exist_ok=True)
    stamp = cache / "inputs.sha256"
    if stamp.exists() and stamp.read_text().strip() != digest:
        raise ValueError("입력이 바뀌었다. 새 폴더를 지정한다.")
    stamp.write_text(digest + "\n")

    def run(job):
        sid, model, arm = job
        name = f"{sid}-{model}-{arm}"
        path = cache / (name + ".json")
        if path.exists():
            return json.loads(path.read_text())
        mode = arm + ("-rewrite" if sid in REWRITES and arm.startswith("combined") else "")
        text = reader.call(model, prompt(sid), system=params[mode]).strip()
        if not text or text.startswith(
            ("API Error", "Error:", "You've hit", "Credit balance", "Not logged")
        ):
            raise ValueError((name, text[:100]))
        row = {"id": sid, "model": model, "arm": arm, "text": text}
        path.write_text(dump(row))
        return row

    results = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        pending = list(jobs())
        for offset in range(0, len(pending), 10):
            results.extend(pool.map(run, pending[offset : offset + 10]))
            print(len(results), "편 저장", flush=True)
    (cache / "data.json").write_text(dump(results))


def blind(rows):
    # 한 자료에 대한 응답을 묶어 읽되 작성 모델과 판은 보이지 않는다.
    batch = []
    rng = random.Random(61 if INSTALL else 60 if SCOPE else 59)
    for sid in IDS + REWRITES:
        sample = [r for r in rows if r["id"] == sid]
        rng.shuffle(sample)
        batch.extend(sample)
    return batch


def validate_rows(rows):
    if [(r["id"], r["model"], r["arm"]) for r in rows] != list(jobs()) or not all(
        r["text"].strip() for r in rows
    ):
        raise ValueError("생성 조건, 글, 순서를 확인한다.")


def sheet(rows, digest):
    # 검수자는 정답표를 본다. 작성 모델과 사용한 지침, 다른 사람의 판정은 보지 않는다.
    reform = {
        "S5": "백업 의무, 조건부 권고, 주문 예외와 최근 30일 한정을 확인한다.",
        "S6": "초기화 대상을 임의로 정하지 않고 권한 조건의 범위를 물었는지 확인한다.",
        "S7": "실패 조건에 백업이 명시되어 있고 배포 중단 의무를 지켰는지 확인한다.",
        "S58": "비유, 직접 인용, 정도를 확인한다.",
    }
    tasks = {}
    for sid in IDS:
        c = CASES[sid[:-1]]
        n = "ab".index(sid[-1])
        tasks[sid] = {
            "source": prompt(sid),
            "answer": c["answer"][n],
            "why": c["why"][n],
            "extras": c["extras"][n] if SCOPE else c["extras"],
            "allow": c.get("allow", "사전 등록의 계산과 반례 기준을 따른다."),
        }
    for sid in REWRITES:
        tasks[sid] = {"source": prompt(sid), "why": reform[sid]}
    articles = [
        {"number": i, "task": r["id"], "text": r["text"], "findings": None}
        for i, r in enumerate(blind(rows), 1)
    ]
    return {"data_sha256": digest, "tasks": tasks, "articles": articles}


def read_ratings(path, rows, digest):
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or obj.get("data_sha256") != digest:
        raise ValueError("검수한 출력과 다르다.")
    if "articles" in obj:
        # 새 양식은 모든 글에 명시적으로 답해야 한다. null이 통과로 집계되면 안 된다.
        expected = sheet(rows, digest)
        if (
            obj.get("tasks") != expected["tasks"]
            or not isinstance(obj["articles"], list)
            or len(obj["articles"]) != len(rows)
        ):
            raise ValueError("검수할 문제나 글 수가 달라졌다.")
        defects = {}
        for i, (entry, original) in enumerate(zip(obj["articles"], expected["articles"]), 1):
            if not isinstance(entry, dict) or {**entry, "findings": None} != original:
                raise ValueError(f"{i}번 글 또는 순서가 달라졌다.")
            if entry.get("findings") is None:
                raise ValueError(f"{i}번 검수 누락")
            if entry["findings"] != "통과":
                defects[i] = entry["findings"]
    else:
        # 59-61차의 보관 형식에서는 실패 원인만 따로 적었다.
        stored = obj.get("defects")
        if (
            obj.get("reviewed") != len(rows)
            or not isinstance(stored, dict)
            or not set(stored) <= {str(i) for i in range(1, 1 + len(rows))}
        ):
            raise ValueError("검수 누락 또는 번호 오류")
        defects = {int(i): reasons for i, reasons in stored.items()}
    for i, row in enumerate(blind(rows), 1):
        if i not in defects:
            continue
        reasons = defects[i]
        allowed = {"R"} if row["id"] in REWRITES else set("AGX")
        if (
            not isinstance(reasons, dict)
            or not reasons
            or not set(reasons) <= allowed
            or not all(isinstance(v, str) and v.strip() for v in reasons.values())
        ):
            raise ValueError(f"{i}번 검수 형식 오류")
    return defects


def compare(rows, a, b):
    both = set(a) & set(b)
    disputed = set(a) ^ set(b)
    total = len(rows)
    print("통과 여부 일치", f"{total - len(disputed)}/{total}", f"{1 - len(disputed) / total:.1%}")
    print(
        "둘 다 통과",
        total - len(set(a) | set(b)),
        "둘 다 수정",
        len(both),
        "통과 여부 불일치",
        len(disputed),
    )
    print("둘 중 한 명이라도 수정을 요구한 글", len(set(a) | set(b)))
    for i, row in enumerate(blind(rows), 1):
        x, y = a.get(i, {}), b.get(i, {})
        if x.keys() != y.keys():
            category = "통과 여부" if i in disputed else "오류 종류"
            print(i, row["id"], category, "불일치", x or "통과", y or "통과")
    print("일치율은 합의 전 두 기록의 일치 정도다. 글의 정확도나 검수자의 독립성을 보증하지 않는다.")


def report(rows, defects, omit=None):
    for i, row in enumerate(blind(rows), 1):
        row["defects"] = set(defects.get(i, {}))
    print("판 모델 글 결론통과 근거통과 둘다통과 주변생략 세항목통과 쌍통과 재작성실패")
    records = {}
    paired = {}
    for arm in dict.fromkeys(r["arm"] for r in rows):
        for model in [*MODELS, "all"]:
            subset = [r for r in rows if r["arm"] == arm and model in (r["model"], "all")]
            written = [r for r in subset if r["id"] in IDS and r["id"][:-1] != omit]
            passed = {(r["id"], r["model"]) for r in written if not r["defects"]}
            together = {
                (sid[:-1], m) for sid, m in passed if sid.endswith("a") and (sid[:-1] + "b", m) in passed
            }
            pairs = len(together)
            if model == "all":
                paired[arm] = together
            counts = [
                sum(not r["defects"].intersection(keys) for r in written)
                for keys in ("A", "G", "AG", "X")
            ]
            failures = sum("R" in r["defects"] for r in subset)
            print(arm, model, len(written), *counts, len(passed), pairs, failures)
            records[arm, model] = (pairs, counts[2], failures)

    for mode in PAIRS:
        old, new = mode + "-old", mode + "-new"
        a, b = records[old, "all"], records[new, "all"]
        # 작성 모델과 원자료가 같은 쌍만 비교한다. 총수가 같아도 실패한 자료는 다를 수 있다.
        print(mode, "둘 다 통과", len(paired[old] & paired[new]))
        print("후보만 통과", sorted(paired[new] - paired[old]))
        print("기존판만 통과", sorted(paired[old] - paired[new]))
        gain = b[0] - a[0]
        passed = (
            gain >= 3
            and b[1] >= a[1]
            and b[2] <= a[2]
            and all(records[new, m][0] >= records[old, m][0] for m in MODELS)
        )
        print(
            mode,
            f"쌍 {gain:+d}, 결론과 근거 {b[1] - a[1]:+d}, 재작성 실패 {b[2] - a[2]:+d}",
            "수치 통과" if passed else "미달",
        )
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "blind", "report", "verify", "sheet", "compare"])
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--install", action="store_true", help="채택한 짧은판과 기존 스킬을 함께 읽힌 61차"
    )
    group.add_argument("--scope", action="store_true", help="자료를 고정하고 질문만 바꾸는 60차")
    parser.add_argument("--omit", choices=list(CASES), help="민감도 분석에서 뺄 사례쌍")
    parser.add_argument("--dir", type=Path, default=HERE)
    parser.add_argument("--review", type=Path, help="집계할 검수 기록. 기본값은 review.json")
    parser.add_argument("--second", type=Path, help="비교할 두 번째 검수 기록")
    parser.add_argument("--out", type=Path, help="새 검수표를 쓸 경로")
    args = parser.parse_args()
    if args.omit and args.action != "report":
        parser.error("--omit은 민감도 분석에만 쓴다.")
    if bool(args.out) != (args.action == "sheet"):
        parser.error("sheet를 쓸 때만 --out으로 새 파일 경로를 정한다.")
    if bool(args.second) != (args.action == "compare"):
        parser.error("compare를 쓸 때만 --second로 두 번째 검수 기록을 지정한다.")
    if args.review and args.action not in ("compare", "report"):
        parser.error("--review는 compare와 report에서 쓴다.")
    if args.action == "collect":
        if args.dir.resolve() == HERE:
            parser.error("캐시용 --dir를 따로 지정한다.")
        collect(args.dir)
    else:
        data = (args.dir / "data.json").read_text()
        rows = json.loads(data)
        validate_rows(rows)
        if args.action == "blind":
            for i, row in enumerate(blind(rows), 1):
                print(i, row["id"], row["text"].replace("\n", " "), "\n")
        elif args.action == "verify":
            if inputs()[2] != (args.dir / "inputs.sha256").read_text().strip():
                parser.error("저장한 입력과 다르다.")
            print("기준 커밋에서 복원한 두 지침, 자료, 호출 순서, 사전 등록이 저장한 입력과 일치한다.")
        elif args.action == "sheet":
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(sheet(rows, sha(data)), stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        else:
            first = args.review or args.dir / "review.json"
            defects = read_ratings(first, rows, sha(data))
            if args.action == "report":
                report(rows, defects, args.omit)
            else:
                if first.samefile(args.second):
                    parser.error("서로 다른 검수 기록이 필요하다.")
                compare(rows, defects, read_ratings(args.second, rows, sha(data)))
