"""71차에서 Haiku가 설명 파일을 읽지 않은 다섯 입력을 다시 보낸다."""

import argparse
import runpy
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = runpy.run_path(str(HERE.parent / "it70-explain/run.py"))
PAST = RUN["load"](HERE.parent / "it71-conditions/cases.json")
VERSIONS = ("bc0b4be9", "8b3efa6b")
CASES = ("bucket", "capacity", "export", "loss", "percent")
NEW = "bc240ffd"
DIRECT = "k-ste 스킬의 references/explain.md를 먼저 읽고 아래 요청에 답해 줘.\n"


def requests(direct=False):
    labels = ("default", "named") if direct else VERSIONS
    for i, name in enumerate(CASES):
        for label in labels if i % 2 == 0 else reversed(labels):
            prompt = RUN["request"](PAST[name])
            if label == "named":
                prompt = DIRECT + prompt.removeprefix(RUN["PREFIX"])
            rev = NEW if direct else label
            yield [name, label], ("haiku", prompt, RUN["package"](rev), "")


def collect(folder, direct=False):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "recheck.json"
    if path.exists():
        raise FileExistsError("완료한 비교다. 다른 폴더를 지정한다.")
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()
    traces = []
    for job, args in requests(direct):
        row = RUN["cached"](folder, cli, job, args, RUN["write_one"])
        traces.append({k: v for k, v in row.items() if k != "text"})
    RUN["save"](path, {"cli": cli, "rows": traces})


def verify(folder, direct=False):
    data = RUN["load"](folder / "recheck.json")
    counted = Counter()
    for (job, args), row in zip(requests(direct), data["rows"], strict=True):
        if job != row["job"] or row["input"] != RUN["digest"]([data["cli"], job, args]):
            raise ValueError("모델, 질문이나 스킬이 다르다.")
        if row["model"] != data["rows"][0]["model"] or row["retries"] not in range(3):
            raise ValueError("모델 또는 재시도 횟수가 다르다.")
        active = row["active"] and row["body"]
        loaded = "references/explain.md" in row["read"]
        if not active or not set(row["read"]).issubset(args[2]):
            raise ValueError("스킬 본문과 함께 읽은 파일을 확인한다.")
        counted[job[1]] += loaded
        print(*job, "skill", active, "explain", loaded)
    for label in counted:
        print(label, counted[label], "/", len(CASES))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--collect", type=Path, help="Claude Code를 실행해 새 폴더에 기록"
    )
    parser.add_argument(
        "--direct", action="store_true", help="73차의 두 요청 문구 비교"
    )
    args = parser.parse_args()
    folder = HERE.parent / "it73-first" if args.direct else HERE
    if args.collect:
        collect(args.collect, args.direct)
    verify(args.collect or folder, args.direct)
