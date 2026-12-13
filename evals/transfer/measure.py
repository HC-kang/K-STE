"""글 대신 독자의 응답을 채점한다. 모델 호출과 사람 응답에 같은 정답표를 쓴다."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UNKNOWN = "글만으로 결정할 수 없다"


def load_cases():
    rows = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    result = {}
    for row in rows:
        key = row["id"]
        questions = row["questions"]
        if not re.fullmatch(r"T[0-9]{2}", key) or key in result:
            raise ValueError(key)
        if len(questions) != 4 or len(row["extras"]) != 2:
            raise ValueError(key)
        for q, a, b, gold, reason in questions:
            if not (q and a and b and reason and a != b and gold in list("ABC")):
                raise ValueError(key)
        if sum(q[3] == "C" for q in questions) != 1:
            raise ValueError(key)
        if len(markers(row, "\n".join(row["facts"]))) != 2:
            raise ValueError(key)
        result[key] = row
    return result


def markers(case, text):
    # 정해 둔 글자만 센다. 바꿔 쓴 용어나 원리의 누락 여부는 판정하지 않는다.
    return [word for word in case["extras"] if word in text]


def questionnaire(case):
    return "\n\n".join(
        f"{n}. {q}\nA. {a}\nB. {b}\nC. {UNKNOWN}"
        for n, (q, a, b, _, _) in enumerate(case["questions"], 1)
    )


def score(case, answers):
    if not isinstance(answers, str) or not re.fullmatch("[ABC]{4}", answers):
        raise ValueError(f"{case['id']} 응답 형식 오류 {answers!r}")
    gold = "".join(q[3] for q in case["questions"])
    correct = sum(a == g for a, g in zip(answers, gold))
    withheld = sum(a == "C" and a != g for a, g in zip(answers, gold))
    return {
        "correct": correct,
        "wrong": len(gold) - correct - withheld,
        "withheld": withheld,
        "unsupported": int(answers[gold.index("C")] != "C"),
        "perfect": int(gold == answers),
    }
