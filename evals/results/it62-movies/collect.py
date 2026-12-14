"""빈 폴더에서 Claude Code로 영화 예제 답변을 모은다. 기존 결과를 덮어쓰지 않는다."""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SYSTEM = "You are a helpful assistant."
MODELS = ("haiku", "sonnet")


def inputs():
    # 자료가 변해도 같은 입력을 재현할 수 있도록 공개 당시 요청을 쓴다.
    readme = subprocess.check_output(["git", "show", "85a6425d:README.md"], cwd=REPO, text=True)
    request = readme.split("```text\n", 1)[1].split("\n```", 1)[0]
    guide = (HERE.parent / "it57-focus/guide.txt").read_text().rstrip() + "\n\n"
    if not request.startswith(guide):
        raise ValueError("영화 예제의 지침이 달라졌다.")
    first = request[len(guide) :]
    second = (HERE / "PREREG.md").read_text().split("```text\n")[1].split("\n```")[0]
    facts = first.split("\n자료 =\n", 1)[1]
    return guide, (first, second + "\n자료 =\n" + facts)


def ask(model, prompt, system=SYSTEM):
    with tempfile.TemporaryDirectory() as folder:
        result = subprocess.check_output(
            [
                "claude",
                "-p",
                prompt,
                "--model",
                model,
                "--setting-sources",
                "",
                "--system-prompt",
                system,
                "--tools",
                "",
                "--strict-mcp-config",
                "--no-session-persistence",
                "--disable-slash-commands",
                "--output-format",
                "json",
            ],
            cwd=folder,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=180,
        )
    data = json.loads(result)
    if data["is_error"] or not data["result"].strip():
        raise ValueError("답변이 비어 있거나 생성에 실패했다.")
    (actual,) = data["modelUsage"]
    return {"model": actual, "text": data["result"]}


def collect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "data.json").exists():
        raise FileExistsError("완료된 실험이다. 새 폴더를 지정한다.")
    guide, questions = inputs()
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()
    record = {"cli": cli, "system": SYSTEM, "guide": guide, "questions": questions, "answers": []}
    for i, question in enumerate(questions, 1):
        for j, model in enumerate(MODELS):
            order = ("plain", "guide") if (i + j) % 2 else ("guide", "plain")
            pair = []
            for arm in order:
                prompt = guide + question if arm == "guide" else question
                tag = hashlib.sha256((cli + SYSTEM + prompt).encode()).hexdigest()
                path = folder / f"{i}-{model}-{arm}.json"
                if not path.exists():
                    row = {"question": i, "alias": model, "arm": arm, "input": tag, **ask(model, prompt)}
                    path.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n")
                row = json.loads(path.read_text())
                if row["input"] != tag or (row["question"], row["alias"], row["arm"]) != (i, model, arm):
                    raise ValueError(f"입력이 달라졌다. 새 폴더를 쓴다. {path}")
                pair.append(row)
                print(i, row["model"], arm, flush=True)
            if pair[0]["model"] != pair[1]["model"]:
                raise ValueError("비교할 모델 버전이 다르다.")
            record["answers"].extend(pair)
    with (folder / "data.json").open("x") as out:
        out.write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    collect(parser.parse_args().dir)
