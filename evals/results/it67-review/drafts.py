"""기존 답변과 질문을 짝지어 두 검수 요청에 똑같이 제공한다."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {64: "it64-guarantee", 65: "it65-record"}
CONTROLS = {64: (1, 3, 4, 8, 9), 65: (2, 20, 27, 38, 43)}
TARGET = {"62-haiku", "64-B23", "64-B28", "64-B31", "65-B13"}


def load(path):
    return json.loads(path.read_text())


def drafts():
    original = load(HERE.parent / "it62-movies/data.json")
    for row in original["answers"]:
        if row["question"] == 1 and row["arm"] == "guide":
            source = "62-" + row["alias"]
            yield source, "movie", original["questions"][0], row, row["alias"] == "sonnet"

    for number, name in SOURCES.items():
        folder = HERE.parent / name
        questions = dict(zip(("movie", "why"), original["questions"]))
        for case in load(folder / "cases.json"):
            questions[case["id"]] = "독자와 질문 = " + case["question"] + "\n자료 =\n" + case["facts"]
        path = folder / "data.json"
        review = load(folder / "review.json")
        if hashlib.sha256(path.read_bytes()).hexdigest() != review["sha256"]:
            raise ValueError("초안과 판정표가 다르다.")
        rows = load(path)["answers"]
        order = sorted(range(len(rows)), key=lambda i: hashlib.sha256(f"it{number}/{i}".encode()).hexdigest())
        for n, i in enumerate(order, 1):
            row = rows[i]
            key = f"B{n:02}"
            passed = review["findings"][key] == "통과"
            if not passed or n in CONTROLS[number]:
                yield f"{number}-{key}", row["case"], questions[row["case"]], row, passed


def requests():
    simple, detail = (s.split("\n```")[0] for s in (HERE / "PREREG.md").read_text().split("```text\n")[1:])
    return {"simple": simple, "detail": detail}


def jobs(cli, system, digest):
    prompts = requests()
    for i, (source, case, question, row, passed) in enumerate(drafts()):
        pair = []
        for arm in list(prompts)[::1 if i % 2 == 0 else -1]:
            prompt = question + "\n\n초안 =\n" + row["text"] + "\n\n" + prompts[arm]
            fields = {
                "case": case, "repeat": 1, "source": source, "original_pass": passed,
                "alias": row["alias"], "arm": arm, "input": digest(cli + system + prompt),
            }
            pair.append((fields, prompt, system))
        yield pair


def decision(rows, findings):
    accepted = {}
    for arm in requests():
        sample = {r["source"]: (r["original_pass"], findings[k] == "통과")
                  for k, r in rows.items() if r["arm"] == arm}
        if len(sample) != 27 or sum(p for p, _ in sample.values()) != 11:
            raise ValueError("원래 답변의 수가 다르다.")
        target = sum(sample[key][1] for key in TARGET)
        fixed = sum(ok and not control for control, ok in sample.values())
        kept = sum(ok and control for control, ok in sample.values())
        print(arm, target, fixed, kept)
        if target == 5 and fixed >= 14 and kept == 11:
            accepted[arm] = fixed
    if not accepted:
        return "HOLD"
    return "detail" if accepted.get("detail", 0) >= accepted.get("simple", 0) + 2 else "simple"
