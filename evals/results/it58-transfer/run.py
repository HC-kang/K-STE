"""57차 지침의 적용 시험. collect만 모델을 호출한다."""

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAVED = HERE.with_name("it55-explain")
spec = importlib.util.spec_from_file_location("trial55", SAVED / "run.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
GUIDE = (HERE.with_name("it57-focus") / "guide.txt").read_text().strip()


def plan():
    for i, sid in enumerate(T.CASES):
        for j, model in enumerate(T.MODELS):
            for arm in ["clarity", "guide"][:: (-1 if (i + j) % 2 else 1)]:
                yield sid, model, arm
    for i in range(5):
        for arm in ["before", "after"][:: (-1 if i % 2 else 1)]:
            yield "T01", f"repeat{i + 1}", arm


def diagnostic():
    rows = json.loads((SAVED / "data.json").read_text())
    (before,) = [
        r["text"] for r in rows if (r["arm"], r["model"], r["id"]) == ("full-old", "sonnet", "T01")
    ]
    after = before.replace("6시간이 지난 뒤**라면", "정확히 6시간이 된 순간부터**").replace(
        "6시간이 지난 뒤:", "정확히 6시간이 된 순간부터:"
    )
    if before.count("6시간이 지난 뒤") != 2 or "6시간이 지난 뒤" in after:
        raise ValueError("진단 입력이 바뀌었다.")
    return {"before": before, "after": after}


def collect(cache):
    sys.path.insert(0, str(T.EVALS / "reader"))
    import reader

    cache.mkdir(parents=True, exist_ok=True)
    texts = diagnostic()
    instructions = {"guide": GUIDE, "clarity": reader.CLARITY}
    inputs = [
        instructions,
        T.CASES,
        texts,
        reader.BASE_SYS,
        [T.prompt(s) for s in T.CASES],
        [T.read_prompt(s, "") for s in T.CASES],
    ]
    digest = hashlib.sha256(T.dump(inputs).encode()).hexdigest()
    stamp = cache / "inputs.sha256"
    if stamp.exists() and stamp.read_text().strip() != digest:
        raise ValueError("입력이 바뀌었다.")
    stamp.write_text(digest + "\n")

    def run(job):
        sid, model, arm = job
        path = cache / ("-".join(job) + ".json")
        if path.exists():
            row = json.loads(path.read_text())
        else:
            text = (
                texts[arm]
                if arm in texts
                else reader.call(model, instructions[arm] + "\n\n" + T.prompt(sid)).strip()
            )
            if not text or text.startswith(("API Error", "Error:", "You've hit")):
                raise ValueError(job)
            row = {"id": sid, "model": model, "arm": arm, "text": text}
            path.write_text(T.dump(row))
        if "answers" not in row:
            for _ in range(3):
                ans = reader.call(
                    "haiku",
                    T.read_prompt(sid, row["text"]),
                    system="You are a careful reader. Follow the user message only.",
                ).strip()
                if re.fullmatch("[ABC]{4}", ans):
                    row["answers"] = ans
                    path.write_text(T.dump(row))
                    break
            else:
                raise ValueError(job)
        return row

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run, plan()))
    (cache / "data.json").write_text(T.dump(rows))


def report(rows):
    if [(r["id"], r["model"], r["arm"]) for r in rows] != list(plan()):
        raise ValueError("자료 누락 또는 순서 오류")
    for r in rows:
        case = T.CASES[r["id"]]
        r.update(T.score(case, r["answers"]), clean=int(not T.markers(case, r["text"])))
    print("조건 작성자 글수 정답 오답 유보 근거밖판단 전부정답 표지없음")
    sums = {}
    for arm in ["clarity", "guide", "before", "after"]:
        part = [r for r in rows if r["arm"] == arm]
        for model in ["all", *T.MODELS]:
            selected = [r for r in part if model in ("all", r["model"])]
            if selected:
                print(
                    arm,
                    model,
                    len(selected),
                    *(
                        sum(r[k] for r in selected)
                        for k in ("correct", "wrong", "withheld", "unsupported", "perfect", "clean")
                    ),
                )
        if arm in ("before", "after"):
            print("T01 두 번째 답", [r["answers"][1] for r in part])
        else:
            sums[arm] = [sum(r["correct"] for r in part if r["id"] == sid) for sid in T.CASES]
    print("T01-T08 사례별 정답", sums)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["report", "collect"])
    p.add_argument("--dir", type=Path, default=HERE)
    args = p.parse_args()
    if args.action == "collect":
        if args.dir.resolve() == HERE:
            p.error("별도의 캐시 폴더를 지정한다.")
        collect(args.dir)
    else:
        report(json.loads((args.dir / "data.json").read_text()))
