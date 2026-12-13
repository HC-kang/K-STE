"""두 가지 사용자 지시를 대조한다. collect만 모델을 호출한다."""

import argparse
import hashlib
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parents[1]
MODELS = ["haiku", "sonnet"]
ARMS = ["clarity", "guide"]


def plan(cases):
    for i, c in enumerate(cases):
        for j, model in enumerate(MODELS):
            for arm in ARMS[:: (-1 if (i + j) % 2 else 1)]:
                yield c["id"], model, arm


def collect(cache, folder, cases):
    sys.path.insert(0, str(EVALS / "reader"))
    import reader

    cache.mkdir(parents=True, exist_ok=True)
    guide = folder / "guide.txt"
    instructions = {"clarity": reader.CLARITY, "guide": guide.read_text().strip()}
    inputs = json.dumps([instructions, cases, reader.BASE_SYS], ensure_ascii=False)
    tag = hashlib.sha256(inputs.encode()).hexdigest()
    stamp = cache / "inputs.sha256"
    if stamp.exists() and stamp.read_text().strip() != tag:
        raise ValueError("입력이 바뀌었다.")
    stamp.write_text(tag + "\n")

    def write(job):
        sid, model, arm = job
        c = next(c for c in cases if c["id"] == sid)
        path = cache / ("-".join(job) + ".txt")
        msg = instructions[arm] + "\n\n" + c["task"] + "\n\n" + "\n".join("- " + f for f in c["facts"])
        if not path.exists():
            text = reader.call(model, msg).strip()
            if not text or text.startswith(("API Error", "Error:", "You've hit")):
                raise ValueError(job)
            path.write_text(text)
        return {"id": sid, "model": model, "arm": arm, "text": path.read_text()}

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(write, plan(cases)))
    (cache / "data.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")


def report(rows, audit):
    if set(audit) != {str(i + 1) for i in range(len(rows))}:
        raise ValueError("검수 누락")
    for i, r in enumerate(rows, 1):
        missed, extras, added, reason = audit[str(i)]
        if (
            not set(missed) <= {1, 2, 3}
            or not set(extras) <= {1, 2}
            or added not in (0, 1)
            or (not reason and (missed or extras or added))
        ):
            raise ValueError(i)
        r.update(
            complete=not missed,
            focused=not extras,
            invented=added,
            passed=not (missed or extras or added),
        )
    print("조건 모델 글수 관계보존 주변정보없음 근거밖결론 통과 실패한검수번호")
    for arm in ARMS:
        for model in [*MODELS, "all"]:
            part = [r for r in rows if r["arm"] == arm and model in ("all", r["model"])]
            print(
                arm,
                model,
                len(part),
                *(sum(r[k] for r in part) for k in ["complete", "focused", "invented", "passed"]),
                [i for i, r in enumerate(rows, 1) if r in part and not r["passed"]],
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["collect", "blind", "report"])
    p.add_argument("--dir", type=Path)
    p.add_argument("--focus", action="store_true", help="57차 수정 지침과 자료를 쓴다.")
    args = p.parse_args()
    folder = HERE.with_name("it57-focus") if args.focus else HERE
    cases = json.loads((folder / "cases.json").read_text())
    path = args.dir or folder
    if args.action == "collect":
        if path.resolve() in (HERE, HERE.with_name("it57-focus")):
            p.error("새 출력 폴더를 지정한다.")
        collect(path, folder, cases)
    else:
        data = json.loads((path / "data.json").read_text())
        if [(r["id"], r["model"], r["arm"]) for r in data] != list(plan(cases)):
            raise ValueError("산출물 순서 또는 개수 오류")
        random.Random(57 if args.focus else 56).shuffle(data)
        if args.action == "blind":
            for i, row in enumerate(data, 1):
                print(i, row["id"], row["text"], "\n")
        else:
            audit = json.loads((path / "review.json").read_text())
            digest = hashlib.sha256((path / "data.json").read_text().encode()).hexdigest()
            if audit.pop("data_sha256") != digest:
                raise ValueError("검수한 글과 현재 출력이 다르다. 다시 검수한다.")
            report(data, audit)
