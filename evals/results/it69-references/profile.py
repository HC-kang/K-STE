"""69차에서 비교할 두 참고 자료와 공통 지침을 당시 공개 파일에서 복원한다."""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = "63614e2f4410c7b49090c5d08487982fa6d73056"
CANDIDATE = "d1aabb7d8ad422df7ff2e7d84755c53204be47fc"


def read(name, ref=BASE):
    return subprocess.check_output(["git", "show", ref + ":" + name], cwd=REPO, text=True)


def inputs(system, questions):
    prompt = read("prompts/system-prompt.md")
    short = prompt.split("<!-- short:start -->")[1].split("<!-- short:end -->")[0].strip()
    body = read("skills/k-ste/SKILL.md").split("---", 2)[2].strip()
    base = system + "\n\n" + short + "\n\n" + body
    systems = {}
    for arm, ref in [("before", BASE), ("after", CANDIDATE)]:
        meaning = read("skills/k-ste/references/meaning.md", ref)
        for suffix, task in [("", "explain"), ("-rewrite", "rewrite")]:
            task_text = read(f"skills/k-ste/references/{task}.md", ref)
            systems[arm + suffix] = base + "\n\n" + task_text + "\n\n" + meaning
    for path in [HERE / "cases.json", HERE.parent / "it65-record/cases.json"]:
        for case in json.loads(path.read_text()):
            key = case["id"]
            if path.parent != HERE and key not in ("fixed", "route", "trace", "only"):
                continue
            if key.startswith("S-"):
                questions[key] = case["request"]
            else:
                questions[key] = "독자와 질문 = " + case["question"] + "\n자료 =\n" + case["facts"]
    return systems, questions


def decision(rows, findings):
    def score(arm, cases, issues="AGX"):
        return sum(
            findings[k] == "통과" or not set(findings[k]).intersection(issues)
            for k, row in rows.items() if row["case"] in cases and row["arm"] == arm
        )

    cross = {"cosmos", "edit", "send", "received"}
    rest = {"movie", "why", "fixed", "route", "trace", "only"}
    rewrite = {"S-observed", "S-rule"}
    arms = ("before", "after")
    for label, group, issues in (("azure conclusions", cross, "A"), ("azure all", cross, "AGX"),
                                 ("other conclusions", rest, "A"), ("other all", rest, "AGX"),
                                 ("rewrite", rewrite, "R")):
        print(label, *(score(arm, group, issues) for arm in arms))
    return (score("after", cross) == 8 and score("after", rewrite, "R") == 4
            and all(score("after", rest, metric) >= score("before", rest, metric)
                    for metric in ("A", "AGX")))
