"""지정한 Git 커밋에서 스킬과 복사용 지침을 꺼내 새 폴더에 담는다."""

import argparse
import hashlib
import subprocess
from pathlib import Path
from time import gmtime
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/k-ste"
FILES = (
    "SKILL.md",
    "references/explain.md",
    "references/genres.md",
    "references/meaning.md",
    "references/rewrite.md",
    "references/word-swaps.md",
)
PROMPTS = {
    "short.txt": ("prompts/system-prompt.md", "short"),
    "full.txt": ("prompts/system-prompt.md", "full"),
    "explain-short.txt": ("prompts/explain-short.md", "short"),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def prompt(text, section):
    start = f"<!-- {section}:start -->"
    end = f"<!-- {section}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"{section}의 시작과 끝 표지가 각각 한 개씩 있어야 한다.")
    body, found, _ = text.partition(start)[2].partition(end)
    if not found or not body.strip():
        raise ValueError(f"{section}의 본문이 비었거나 표지 순서가 잘못됐다.")
    return body.strip("\n").encode("utf-8")


def build(ref, output):
    commit = (
        git("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
        .decode()
        .strip()
    )
    # ZIP에 링크나 검수하지 않은 파일이 섞이거나 참고 자료가 빠지면 중단한다.
    tree = git("ls-tree", "-r", "--format=%(objectmode) %(path)", f"{commit}:{SKILL}")
    if sorted(tree.decode().splitlines()) != sorted(f"100644 {name}" for name in FILES):
        raise ValueError("태그로 묶을 스킬 파일의 경로나 종류가 배포 목록과 다르다.")
    texts = {
        name: prompt(git("show", f"{commit}:{path}").decode(), section)
        for name, (path, section) in PROMPTS.items()
    }
    timestamp = int(git("show", "-s", "--format=%ct", commit))
    date = gmtime(timestamp)[:6]
    output.mkdir()
    archive = output / "k-ste.zip"
    with ZipFile(archive, "x") as bundle:
        bundle.comment = commit.encode("ascii")
        for name in FILES:
            entry = ZipInfo(f"k-ste/{name}", date)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(
                entry, git("show", f"{commit}:{SKILL}/{name}"), ZIP_DEFLATED
            )
    for name, data in texts.items():
        (output / name).write_bytes(data)
    sums = "".join(
        f"{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.name}\n"
        for file in sorted(output.iterdir())
    )
    (output / "SHA256SUMS").write_bytes(sums.encode("ascii"))
    return commit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", help="커밋 또는 태그")
    parser.add_argument("output", type=Path, help="새로 만들 폴더")
    args = parser.parse_args()
    print(build(args.ref, args.output))
