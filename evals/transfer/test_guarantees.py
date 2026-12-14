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
    def test_grouped_inputs_preserve_every_fact(self):
        m = runpy.run_path(str(RESULTS / "it68-input/inputs.py"))
        pairs = m["requests"]()
        self.assertEqual(len(pairs), 11)
        guide = (RESULTS / "it57-focus/guide.txt").read_text() + "\n"
        for name, pair in pairs.items():
            with self.subTest(name=name):
                self.assertTrue(all(prompt.startswith(guide) for prompt in pair.values()))
                original = pair["original"].split("\n자료 =\n")[1]
                grouped = pair["grouped"].split("\n자료 =\n")[1]
                # 영화 원자료는 한 줄에 문장이 여러 개다.
                source = original.splitlines() if name == "movie" else re.split(r"(?<=\.) ", original)
                facts = [line for line in grouped.splitlines() if line and line not in ("입력", "규칙", "실행 기록")]
                self.assertCountEqual(source, facts)
        for broken in [[[0], [], []], [[0], [1], [1]]]:
            with self.assertRaises(ValueError):
                m["group"]("질문", ["가", "나"], broken)

    def test_review_pair(self):
        folder = RESULTS / "it67-review"
        rows = LOAD(folder / "data.json")["answers"][:2]
        self.assertEqual([r["source"] for r in rows], ["62-haiku", "62-haiku"])
        self.assertEqual([r["arm"] for r in rows], ["simple", "detail"])
        self.assertEqual(quoted((folder / "RESULTS.md").read_text()), [r["text"] for r in rows])

    def test_reference_pair(self):
        folder = RESULTS / "it69-references"
        rows = LOAD(folder / "data.json")["answers"]
        pair = [r for r in rows if r["alias"] == "haiku" and r["case"] == "cosmos"]
        self.assertEqual([r["arm"] for r in pair], ["before", "after"])
        self.assertEqual(quoted((folder / "RESULTS.md").read_text()), [r["text"] for r in pair])
        profile = runpy.run_path(str(folder / "profile.py"))
        for ref in (profile["BASE"], profile["CANDIDATE"]):
            git = subprocess.run(["git", "cat-file", "-e", ref], cwd=RESULTS, capture_output=True, check=False)
            if git.returncode:
                self.skipTest("69차 입력을 복원할 기준 커밋이 없다.")
        output = subprocess.check_output([sys.executable, str(RUN), "--references", "report"], text=True)
        self.assertIn("azure conclusions 8 8\nazure all 8 6\nother conclusions 11 12\n"
                      "other all 7 8\nrewrite 4 4\nHOLD", output)
        # 보고서의 두 판정을 임시 검수표에서만 바꿔 채택 기준에 미치는 영향을 확인한다.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.json"
            cmd = [sys.executable, str(RUN), "--references"]
            subprocess.check_call(cmd + ["sheet", "--out", str(path)])
            sheet = LOAD(path)
            for key, finding in LOAD(folder / "review.json")["findings"].items():
                sheet[key]["findings"] = finding
            for key, decision in (("B04", "HOLD"), ("B11", "PASS")):
                sheet[key]["findings"] = "통과"
                path.write_text(json.dumps(sheet))
                trial = subprocess.check_output(cmd + ["report", "--ratings", str(path)], text=True)
                self.assertEqual(trial.splitlines()[-1], decision)
            comparison = subprocess.check_output(cmd + ["compare", "--second", str(path)], text=True)
            self.assertIn("통과 여부 일치 46/48", comparison)

    def test_selected_pairs(self):
        for folder, arms in [
            (STUDY, ["five", "six"]),
            (RESULTS / "it65-record", ["five", "six"]),
            (RESULTS / "it68-input", ["original", "grouped"]),
        ]:
            rows = LOAD(folder / "data.json")["answers"][:2]
            self.assertEqual([row["arm"] for row in rows], arms)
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

    def test_compare_disagreements(self):
        rows = TRIAL["blind"](LOAD(STUDY / "data.json"))
        sheet = TRIAL["sheet"](rows)
        for record in sheet.values():
            record["findings"] = "통과"
        sheet["B02"]["findings"] = {"G": "근거 1"}
        sheet["B03"]["findings"] = {"G": "근거 1"}
        with tempfile.TemporaryDirectory() as folder:
            left, right = [Path(folder) / name for name in ("a.json", "b.json")]
            left.write_text(json.dumps(sheet))
            sheet["B01"]["findings"] = {"X": "관련성"}
            sheet["B02"]["findings"] = {"A": "결론"}
            sheet["B03"]["findings"] = {"G": "근거 2"}
            right.write_text(json.dumps(sheet))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                TRIAL["compare"](STUDY, left, right)
            for term in ("B01", "B02", "오류 종류", "B03", "판정 근거 문구",
                         "39/40 97.5%", "둘 다 통과 37 둘 다 수정 2 통과 여부 불일치 1"):
                self.assertIn(term, out.getvalue())
            with self.assertRaises(ValueError):
                TRIAL["compare"](STUDY, left, left)
            sheet["B01"]["text"] = "변경한 답변"
            right.write_text(json.dumps(sheet))
            with self.assertRaises(ValueError):
                TRIAL["compare"](STUDY, left, right)

    def test_skill_profile(self):
        base = runpy.run_path(str(RESULTS / "it66-k6/profile.py"))["BASE"]
        git = subprocess.run(["git", "cat-file", "-e", base], cwd=RESULTS, capture_output=True, check=False)
        if git.returncode:
            self.skipTest("66차 입력을 복원할 기준 커밋이 없다.")
        output = subprocess.check_output([sys.executable, str(RUN), "--skill", "report"], text=True)
        self.assertIn("movie conclusions 5 6\nmovie all 2 3\nrewrite 4 5\nother 6 7\nHOLD", output)
