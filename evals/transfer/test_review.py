"""가상 검수 기록 두 개로 누락, 일치, 통과와 오류 분류의 차이를 검사한다."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

EXPERIMENT = Path(__file__).resolve().parents[1] / "results/it59-contrast/run.py"


class Review(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.first = Path(folder.name) / "a.json"
        self.second = Path(folder.name) / "b.json"
        self.command("sheet", "--out", self.first)
        self.sheet = json.loads(self.first.read_text())

    def command(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(EXPERIMENT), "--install", *args],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(ok, result.returncode == 0, result.stderr)
        return result.stdout if ok else result.stderr

    def test_mask_and_completeness(self):
        self.assertEqual(len(self.sheet["articles"]), 80)
        for row in self.sheet["articles"]:
            self.assertEqual(set(row), {"number", "task", "text", "findings"})
            self.assertIn(row["task"], self.sheet["tasks"])
            self.assertIsNone(row["findings"])
        self.assertIn("allow", self.sheet["tasks"]["P1b"])
        self.assertIn("검수 누락", self.command("report", "--review", self.first, ok=False))
        self.command("sheet", "--out", self.first, ok=False)
        self.assertEqual(json.loads(self.first.read_text()), self.sheet)

    def test_comparison_does_not_hide_disputed_failures(self):
        entries = self.sheet["articles"]
        for row in entries:
            row["findings"] = "통과"
        entries[0]["findings"] = {"G": "근거가 없다."}
        entries[1]["findings"] = {"A": "답이 다르다."}
        self.first.write_text(json.dumps(self.sheet))
        entries[0]["findings"] = {"A": "답이 다르다."}
        entries[1]["findings"] = "통과"
        entries[-1]["findings"] = {"R": "인용이 바뀌었다."}
        self.second.write_text(json.dumps(self.sheet))
        text = self.command("compare", "--review", self.first, "--second", self.second)
        for message in (
            "78/80",
            "둘 다 수정 1",
            "수정을 요구한 글 3",
            "오류 종류 불일치",
            "통과 여부 불일치 2",
        ):
            self.assertIn(message, text)
        self.command("compare", "--review", self.first, "--second", self.first, ok=False)

    def test_bad_review(self):
        for row in self.sheet["articles"]:
            row["findings"] = "통과"
        for key, value in (
            ("findings", {"R": "잘못 분류했다."}),
            ("findings", {"G": " "}),
            ("findings", {}),
            ("number", 2),
            ("text", "바뀐 본문"),
        ):
            row = self.sheet["articles"][0]
            previous = row[key]
            row[key] = value
            self.first.write_text(json.dumps(self.sheet))
            self.command("report", "--review", self.first, ok=False)
            row[key] = previous
        self.sheet["tasks"]["P1a"]["why"] = "바뀐 근거"
        self.first.write_text(json.dumps(self.sheet))
        self.command("report", "--review", self.first, ok=False)
