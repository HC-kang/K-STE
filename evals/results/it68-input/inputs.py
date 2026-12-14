"""68차에 입력 문장을 하나도 빼거나 더하지 않고 자료의 역할에 따라 묶는다."""

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("original", "grouped")


def group(question, sentences, indices):
    flat = [i for group in indices for i in group]
    if sorted(flat) != list(range(len(sentences))) or len(indices) != 3:
        raise ValueError(f"원자료의 문장이 빠졌거나 중복됐다. {question}")
    sections = []
    for label, group in zip(("입력", "규칙", "실행 기록"), indices):
        if group:
            sections.append(label + "\n" + "\n".join(sentences[i] for i in group))
    return question + "\n\n자료 =\n" + "\n\n".join(sections)


def requests():
    old = json.loads((HERE.parent / "it62-movies/data.json").read_text())
    movie = old["questions"][0]
    first = (HERE / "PREREG.md").read_text().split("```text\n")[1].split("\n```")[0]
    lines = movie.split("\n자료 =\n")[1].splitlines()
    pairs = {"movie": (movie, group(first, lines, [[0], [1, 2], [3]]))}
    cases = {}
    for path in ("it64-guarantee", "it65-record"):
        for c in json.loads((HERE.parent / path / "cases.json").read_text()):
            # 두 차수에 limit이 하나씩 있다. 주문 조회만 쓴다.
            if path == "it64-guarantee" and c["id"] == "limit":
                continue
            cases[c["id"]] = c
    for name, (question, *indices) in json.loads((HERE / "cases.json").read_text()).items():
        facts = cases[name]["facts"]
        original = "독자와 질문 = " + cases[name]["question"]
        revised = original.split(". ", 1)[0] + ". " + question
        sentences = re.split(r"(?<=\.) ", facts)
        pairs[name] = (original + "\n자료 =\n" + facts, group(revised, sentences, indices))
    return {name: {arm: old["guide"] + q for arm, q in zip(ARMS, pair)} for name, pair in pairs.items()}
