"""report는 호출 기록을 집계한다. collect만 Claude Code를 실행한다."""

import argparse
import hashlib
import json
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "85a6425d"
ARMS = ("before", "after")
MODELS = ("haiku", "sonnet")
CASES = json.loads((HERE / "cases.json").read_text())


def jobs():
    for group, cases in CASES.items():
        for i, name in enumerate(cases):
            for j, model in enumerate(MODELS):
                for arm in ARMS if (i + j) % 2 == 0 else reversed(ARMS):
                    yield group, name, model, arm


def skill(arm):
    original = subprocess.check_output(
        ["git", "show", f"{BASE}:skills/k-ste/SKILL.md"], cwd=ROOT, text=True
    )
    if arm == "before":
        return original
    intro = (HERE / "PREREG.md").read_text().split("\n> ")[1].splitlines()[0]
    prefix, rest = original.split("description: ", 1)
    _, tail = rest.split(" New text includes", 1)
    return f"{prefix}description: {intro} New text includes{tail}"


def fingerprint(cli, prompt, version):
    return hashlib.sha256((cli + prompt + version).encode()).hexdigest()


def references():
    """현재 스킬의 변경과 무관하게 두 판에 같은 기준 커밋의 자료를 제공한다."""
    prefix = "skills/k-ste/references"
    names = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", BASE, prefix], cwd=ROOT, text=True
    ).splitlines()
    if len(names) != 5:
        raise ValueError("63차의 참고 자료 다섯 개를 복원할 수 없다.")
    return {
        Path(name).relative_to(prefix): subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        for name in names
    }


def trace(events):
    """Skill 요청과 도구 실행 결과를 ID로 연결한다. 대화 내용과 개인 경로는 남기지 않는다."""
    calls, success = set(), set()
    initialized = None
    result = None
    for event in events:
        if event.get("subtype") == "init":
            initialized = event
        elif event["type"] == "result":
            result = event
        elif event["type"] in ("assistant", "user"):
            for part in event["message"]["content"]:
                if not isinstance(part, dict):
                    continue
                if (
                    part.get("type") == "tool_use"
                    and part["name"] == "Skill"
                    and part["input"].get("skill") == "k-ste"
                ):
                    calls.add(part["id"])
                if part.get("type") == "tool_result" and not part.get("is_error"):
                    success.add(part["tool_use_id"])
    if not initialized or "k-ste" not in initialized["skills"] or initialized["mcp_servers"]:
        raise ValueError("실험용 스킬 목록이나 서버 설정이 다르다.")
    if not result or result["is_error"] or not result["result"].strip():
        raise ValueError("응답이 없다.")
    return {"model": initialized["model"], "calls": len(calls), "success": len(calls & success)}


def collect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "traces.json").exists():
        raise FileExistsError("완료된 실험이다. 새 폴더를 지정한다.")
    files = references()
    cli = subprocess.check_output(["claude", "--version"], text=True).strip()
    versions = {arm: skill(arm) for arm in ARMS}

    def run_one(job):
        group, name, model, arm = job
        prompt = CASES[group][name]
        path = folder / f"{name}-{model}-{arm}.json"
        tag = fingerprint(cli, prompt, versions[arm])
        if not path.exists():
            with tempfile.TemporaryDirectory() as work:
                dest = Path(work) / ".claude/skills/k-ste"
                (dest / "references").mkdir(parents=True)
                for relative, raw in files.items():
                    (dest / "references" / relative).write_bytes(raw)
                (dest / "SKILL.md").write_text(versions[arm])
                stream = subprocess.check_output(
                    [
                        "claude",
                        "-p",
                        prompt,
                        "--model",
                        model,
                        "--setting-sources",
                        "project",
                        "--strict-mcp-config",
                        "--tools",
                        "Skill,Read",
                        "--allowedTools",
                        "Skill Read",
                        "--no-session-persistence",
                        "--output-format",
                        "stream-json",
                        "--verbose",
                    ],
                    cwd=work,
                    text=True,
                    timeout=200,
                )
                counts = trace(map(json.loads, stream.splitlines()))
            path.write_text(json.dumps({"job": job, "input": tag, **counts}) + "\n")
        row = json.loads(path.read_text())
        if tuple(row["job"]) != job or row["input"] != tag:
            raise ValueError(f"실험 조건이 달라졌다. {path}")
        print(name, model, arm, row["success"], flush=True)
        return row

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run_one, jobs()))
    with (folder / "traces.json").open("x") as out:
        json.dump({"cli": cli, "rows": rows}, out, ensure_ascii=False, indent=2)
        out.write("\n")


def report(folder, verify=False):
    data = json.loads((folder / "traces.json").read_text())
    records = {tuple(r["job"]): r for r in data["rows"]}
    if len(records) != len(data["rows"]) or set(records) != set(jobs()):
        raise ValueError("호출 기록이 중복되거나 빠졌다.")
    if verify:
        versions = {arm: skill(arm) for arm in ARMS}
        for (group, name, model, arm), row in records.items():
            if row["input"] != fingerprint(data["cli"], CASES[group][name], versions[arm]):
                raise ValueError(f"입력이 달라졌다. {name} {model} {arm}")
    passed = True
    for group, cases in CASES.items():
        for model in MODELS:
            counts = Counter()
            for name in cases:
                pair = [records[group, name, model, arm] for arm in ARMS]
                if pair[0]["model"] != pair[1]["model"]:
                    raise ValueError("모델 버전이 다르다.")
                for arm, row in zip(ARMS, pair):
                    if not 0 <= row["success"] <= row["calls"]:
                        raise ValueError("스킬 호출 수와 성공 횟수를 확인한다.")
                    counts[arm] += row["success"] > 0
                    if row["calls"] != row["success"]:
                        passed = False
                if bool(pair[0]["success"]) != bool(pair[1]["success"]):
                    print("changed", name, model)
            a, b = (counts[arm] for arm in ARMS)
            print(group, model, a, b, len(cases))
            passed &= b <= a if group == "excluded" else b >= a
    print("PASS" if passed else "FAIL")
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("report", "verify", "collect"))
    parser.add_argument("--dir", type=Path, default=HERE)
    args = parser.parse_args()
    if args.command == "collect":
        if args.dir.resolve() == HERE:
            parser.error("collect에는 --dir으로 새 폴더를 지정한다.")
        collect(args.dir)
    if not report(args.dir, verify=args.command == "verify"):
        raise SystemExit(1)
