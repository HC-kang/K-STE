"""정식판의 내용과 설치 출처를 네트워크 없이 검사한다."""

import hashlib
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import build_release as release

LATEST = "https://github.com/HC-kang/K-STE/releases/latest/download/k-ste.zip"


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.temp = Path(work.name)

    def test_assets_match_one_commit(self):
        out = self.temp / "assets"
        commit = release.build("HEAD", out)
        self.assertEqual(commit, release.git("rev-parse", "HEAD").decode().strip())
        with ZipFile(out / "k-ste.zip") as archive:
            self.assertEqual(archive.comment.decode(), commit)
            self.assertIsNone(archive.testzip())
            files = release.git("ls-tree", "-r", "--name-only", commit, "skills/k-ste")
            self.assertCountEqual(
                archive.namelist(),
                [p.removeprefix("skills/") for p in files.decode().splitlines()],
            )
            for name in archive.namelist():
                self.assertEqual(
                    archive.read(name), release.git("show", f"{commit}:skills/{name}")
                )
        for name, (path, section) in release.PROMPTS.items():
            text = release.git("show", f"{commit}:{path}").decode()
            body = text.split(f"<!-- {section}:start -->\n")[1].split(
                f"\n<!-- {section}:end -->"
            )[0]
            self.assertEqual((out / name).read_bytes(), body.encode())
        files = {"short.txt", "full.txt", "explain-short.txt", "k-ste.zip"}
        self.assertEqual({p.name for p in out.iterdir()}, files | {"SHA256SUMS"})
        checksums = (out / "SHA256SUMS").read_text().splitlines()
        self.assertCountEqual(
            checksums,
            [
                f"{hashlib.sha256((out / name).read_bytes()).hexdigest()}  {name}"
                for name in files
            ],
        )
        release.build(commit, self.temp / "again")
        self.assertEqual(
            (out / "SHA256SUMS").read_bytes(),
            (self.temp / "again/SHA256SUMS").read_bytes(),
        )

    def test_does_not_replace_existing_output(self):
        with self.assertRaises(FileExistsError):
            release.build("HEAD", self.temp)
        self.assertFalse(list(self.temp.iterdir()))

    def test_rejects_unreviewed_incomplete_or_linked_files(self):
        tree = [f"100644 {name}" for name in release.FILES]
        for change in (
            tree + ["100644 extra"],
            tree[1:],
            ["120000 SKILL.md", *tree[1:]],
        ):
            out = self.temp / "assets"
            results = [b"0" * 40, "\n".join(change).encode()]
            with (
                patch.object(release, "git", side_effect=results),
                self.assertRaises(ValueError),
            ):
                release.build("HEAD", out)
            self.assertFalse(out.exists())

    def test_rejects_ambiguous_prompt(self):
        start = "<!-- short:start -->"
        end = "<!-- short:end -->"
        for text in (start, start + end, end + start, start + "글" + end + start):
            with self.assertRaises(ValueError):
                release.prompt(text, "short")

    def test_documented_installs_match_script_and_forward_options(self):
        fake = self.temp / "npx"
        fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 17\n')
        fake.chmod(0o755)
        options = ["--agent", "codex", "claude-code", "--project", "--yes"]
        run = subprocess.run(
            ["sh", str(release.ROOT / "scripts/install.sh"), *options],
            check=False,
            cwd=self.temp,
            env={**os.environ, "PATH": f"{self.temp}:{os.environ['PATH']}"},
            text=True,
            capture_output=True,
        )
        self.assertEqual(run.returncode, 17)
        args = run.stdout.splitlines()
        self.assertEqual(args[1:], ["add", LATEST, "--skill", "k-ste", *options])
        base = "npx " + " ".join(args[:5])
        readme = (release.ROOT / "README.md").read_text()
        self.assertIn(f"\n{base}\n", readme)
        guide = (release.ROOT / "docs/install.md").read_text()
        latest, fixed = guide.split("## 특정 버전 설치하기")
        commands = re.findall(r"^npx skills\S* add .+$", latest, flags=re.MULTILINE)
        self.assertTrue(commands)
        for command in commands:
            self.assertTrue(command.startswith(f"{base} --agent "), command)
        self.assertRegex(fixed, r"HC-kang/K-STE@v\d+\.\d+\.\d+ --skill k-ste")


if __name__ == "__main__":
    unittest.main()
