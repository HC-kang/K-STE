"""55차 재현. collect만 모델을 사용한다. report는 저장된 출력을 다시 채점한다."""

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parents[1]
sys.path.insert(0, str(EVALS / "transfer"))
from measure import load_cases, markers, questionnaire, score

CASES = load_cases()
MODELS = ["sonnet", "haiku"]
PAIRS = ["short", "full", "combined"]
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
        result = {"clarity": reader.BASE_SYS + "\n\n" + reader.CLARITY}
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
    for n, sid in enumerate([*CASES, *REWRITES]):
        for m, model in enumerate(MODELS):
            if sid in CASES:
                yield sid, model, "clarity"
            for j, mode in enumerate(PAIRS):
                for rev in ("old", "new") if (n + m + j) % 2 == 0 else ("new", "old"):
                    yield sid, model, f"{mode}-{rev}"


def prompt(sid):
    if sid in CASES:
        c = CASES[sid]
        return c["task"] + "\n아래 사실만 근거로 써 줘.\n\n" + "\n".join("- " + f for f in c["facts"])
    return (EVALS / "scenarios" / f"{sid}.txt").read_text().strip()


def read_prompt(sid, text):
    return (
        "다음 글에 근거해 각 사례를 판단한다. 적힌 규칙을 새 사례에 적용해도 된다. "
        "근거가 부족하면 C를 고른다. 순서대로 답 네 글자만 붙여 쓴다.\n\n<글>\n"
        + text
        + "\n</글>\n\n"
        + questionnaire(CASES[sid])
    )


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def collect(cache):
    sys.path.insert(0, str(EVALS / "reader"))
    import reader

    params = systems(reader)
    cache.mkdir(parents=True, exist_ok=True)
    inputs = [params, CASES, [prompt(s) for s in REWRITES], "haiku", [read_prompt(s, "") for s in CASES]]
    digest = hashlib.sha256(dump(inputs).encode()).hexdigest()
    stamp = cache / "inputs.sha256"
    if stamp.exists() and stamp.read_text().strip() != digest:
        raise ValueError("입력이 바뀌었다. 새 폴더를 지정한다.")
    stamp.write_text(digest + "\n")

    def run(job):
        sid, model, arm = job
        name = f"{sid}-{model}-{arm}"
        path = cache / (name + ".json")
        row = json.loads(path.read_text()) if path.exists() else {}
        if "text" not in row:
            mode = arm + ("-rewrite" if sid in REWRITES and arm.startswith("combined") else "")
            text = (
                prompt(sid) if model == "source" else reader.call(model, prompt(sid), system=params[mode])
            )
            if not text.strip() or text.startswith(("API Error", "Error:", "You've hit")):
                raise ValueError(name)
            row = {"id": sid, "model": model, "arm": arm, "text": text.strip()}
            path.write_text(dump(row))
        if sid in CASES and "answers" not in row:
            for _ in range(3):
                ans = reader.call(
                    "haiku",
                    read_prompt(sid, row["text"]),
                    system="You are a careful reader. Follow the user message only.",
                ).strip()
                if re.fullmatch("[ABC]{4}", ans):
                    row["answers"] = ans
                    path.write_text(dump(row))
                    break
            else:
                raise ValueError((name, ans))
        return row

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, [*((s, "source", "source") for s in CASES), *jobs()]))
    (cache / "data.json").write_text(dump(rows))


def blind(rows):
    batch = [r for r in rows if r["id"] in REWRITES]
    random.Random(55).shuffle(batch)
    return batch


def report(rows, checks):
    expected = set(jobs()) | {(s, "source", "source") for s in CASES}
    if len(rows) != len(expected) or {(r["id"], r["model"], r["arm"]) for r in rows} != expected:
        raise ValueError("판, 모델 또는 사례가 누락되거나 중복됐다.")
    failed = {int(i) for i in checks["failures"]}
    if not failed <= set(range(1, 49)) or checks["reviewed"] != len(blind(rows)):
        raise ValueError("재작성 검수 누락")
    print("T01 2번", [r["answers"][1] for r in rows if r["id"] == "T01" and r["arm"] != "source"])
    print("판              정답 오답 유보 근거밖 전부정답 표지없음 동시통과 Sonnet Haiku 재작성실패")
    for arm in dict.fromkeys(r["arm"] for r in rows):
        subset = [r for r in rows if r["arm"] == arm and r["id"] in CASES]
        scores = [score(CASES[r["id"]], r["answers"]) for r in subset]
        clean = [not markers(CASES[r["id"]], r["text"]) for r in subset]
        passed = [r["model"] for r, c, s in zip(subset, clean, scores) if c and s["perfect"]]
        nfail = sum(i in failed and r["arm"] == arm for i, r in enumerate(blind(rows), 1))
        print(
            f"{arm:16}",
            *(f"{sum(s[k] for s in scores):3}" for k in scores[0]),
            sum(clean),
            len(passed),
            *(passed.count(m) for m in MODELS),
            nfail if "-" in arm else "-",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "blind", "report"])
    parser.add_argument("--dir", type=Path, default=HERE)
    args = parser.parse_args()
    if args.action == "collect":
        if args.dir.resolve() == HERE:
            parser.error("--dir로 별도의 캐시 폴더를 지정한다.")
        collect(args.dir)
    else:
        data = json.loads((args.dir / "data.json").read_text())
        if args.action == "blind":
            for i, row in enumerate(blind(data), 1):
                print(i, row["id"], row["text"], "\n")
        else:
            audit = json.loads((args.dir / "review.json").read_text())
            digest = hashlib.sha256((args.dir / "data.json").read_text().encode()).hexdigest()
            if audit.pop("data_sha256") != digest:
                raise ValueError("검수한 글과 현재 출력이 다르다. 다시 검수한다.")
            report(data, audit)
