"""모델을 부르지 않고 관측과 보장 실험의 입력, 검수표, 공개 인용을 대조한다."""

import contextlib
import copy
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"
STUDY = RESULTS / "it64-guarantee"
RUN = STUDY / "run.py"
TRIAL = runpy.run_path(str(RUN))
LOAD = TRIAL["load"]


def quoted(text):
    return ["\n".join(line[2:] for line in group.splitlines())
            for group in re.findall(r"(?m)(?:^>[^\n]*\n)+", text)]


class Guarantees(unittest.TestCase):
    def test_selected_pairs(self):
        for folder in [STUDY, RESULTS / "it65-record"]:
            rows = LOAD(folder / "data.json")["answers"][:2]
            self.assertEqual([row["arm"] for row in rows], ["five", "six"])
            self.assertTrue(all((r["case"], r["alias"], r["repeat"]) == ("movie", "haiku", 1) for r in rows))
            page = (folder / "RESULTS.md").read_text()
            self.assertEqual(quoted(page), [r["text"] for r in rows])

    def test_missing_or_changed_input(self):
        data = LOAD(STUDY / "data.json")
        for field, value in [("text", ""), ("model", "other"), ("input", "0"), ("arm", "six")]:
            changed = copy.deepcopy(data)
            changed["answers"][0][field] = value
            with self.assertRaises(ValueError):
                TRIAL["blind"](changed)
        data["answers"].pop()
        with self.assertRaises(ValueError):
            TRIAL["blind"](data)

    def test_independent_review(self):
        rows = TRIAL["blind"](LOAD(STUDY / "data.json"))
        sheet = TRIAL["sheet"](rows)
        official = LOAD(STUDY / "review.json")["findings"]
        self.assertEqual(sheet.keys(), official.keys())
        for record in sheet.values():
            self.assertEqual(set(record), {"question", "case", "text", "findings"})
            self.assertIn("자료 =", record["question"])
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder) / "review.json"
            path.write_text(json.dumps(sheet))
            with self.assertRaises(ValueError):
                TRIAL["report"](STUDY, path)
            for key, issues in official.items():
                sheet[key]["findings"] = issues
            path.write_text(json.dumps(sheet))
            self.assertEqual(TRIAL["report"](STUDY, path), TRIAL["report"](STUDY))
            sheet["B01"]["question"] += "?"
            path.write_text(json.dumps(sheet))
            with self.assertRaises(ValueError):
                TRIAL["report"](STUDY, path)

    def test_skill_profile(self):
        base = runpy.run_path(str(RESULTS / "it66-k6/profile.py"))["BASE"]
        git = subprocess.run(["git", "cat-file", "-e", base], cwd=RESULTS, capture_output=True, check=False)
        if git.returncode:
            self.skipTest("66차 입력을 복원할 기준 커밋이 없다.")
        output = subprocess.check_output([sys.executable, str(RUN), "--skill", "report"], text=True)
        self.assertIn("movie conclusions 5 6\nmovie all 2 3\nrewrite 4 5\nother 6 7\nHOLD", output)
