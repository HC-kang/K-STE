"""66차의 기본 짧은판과 스킬 조합을 기준 커밋에서 복원한다."""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = "9468811da9e0ffeaab823d53a2fafd69296d6662"
REWRITES = ("S5", "S6", "S7", "S58")


def original(name):
    return subprocess.check_output(["git", "show", BASE + ":" + name], cwd=REPO, text=True)


def inputs(system, questions):
    prompt = original("prompts/system-prompt.md")
    short = prompt.split("<!-- short:start -->")[1].split("<!-- short:end -->")[0].strip()
    skill = original("skills/k-ste/SKILL.md").split("---", 2)[2]
    rewrite = original("skills/k-ste/references/rewrite.md")
    old = next(s for s in skill.splitlines() if s.startswith("| K6 |"))
    blocks = (HERE / "PREREG.md").read_text().split("```text\n")[1:]
    new, mail = (s.split("\n```", 1)[0] for s in blocks)
    candidate = skill.replace(old, new)
    if skill.count(old) != 1 or (len(skill), len(candidate)) != (6475, 6474):
        raise ValueError("K6 변경 전후를 대조한다.")
    systems = {}
    for name, body in [("before", skill), ("after", candidate)]:
        base = system + "\n\n" + short + "\n\n" + body.strip()
        systems[name] = base
        systems[name + "-rewrite"] = base + "\n\n" + rewrite
    cases = json.loads((HERE.parent / "it65-record/cases.json").read_text())
    for item in cases:
        if item["id"] in {"ttl", "fixed", "route", "trace"}:
            questions[item["id"]] = "독자와 질문 = " + item["question"] + "\n자료 =\n" + item["facts"]
    questions["mail"] = mail
    for case in REWRITES:
        questions[case] = original(f"evals/scenarios/{case}.txt").strip()
    return systems, questions
