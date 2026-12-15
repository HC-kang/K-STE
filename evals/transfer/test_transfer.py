"""네트워크 없이 문항, 판 배정, 채점, 공개한 결과를 검증한다."""

import hashlib
import io
import itertools
import json
import re
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from measure import markers, questionnaire, score
from study import (
    CASES,
    DEFAULT,
    FORMS,
    ROOT,
    TRIAL,
    analyze,
    custom,
    parse,
    plan,
    select,
    study_id,
    survey,
)

REPO = ROOT.parents[1]
ROWS = json.loads(TRIAL.read_text())


def correct(sid):
    return "".join(q[3] for q in CASES[sid]["questions"])


def code(form):
    return ".".join(["test", form, *(correct(sid) + "-12345" for sid, _ in plan(form))])


class Scoring(unittest.TestCase):
    def test_every_possible_response(self):
        self.assertEqual(len(CASES), 8)
        for sid, case in CASES.items():
            for letters in itertools.product("ABC", repeat=4):
                ans = "".join(letters)
                row = score(case, ans)
                self.assertEqual(row["correct"] + row["wrong"] + row["withheld"], 4)
                self.assertEqual(row["perfect"], int(ans == correct(sid)))
                self.assertLessEqual(row["unsupported"], row["wrong"])
            self.assertEqual(score(case, "CCCC")["withheld"], 3)
            self.assertEqual(score(case, "AAAA")["unsupported"], 1)
            self.assertEqual(len(markers(case, "\n".join(case["facts"]))), 2)
            self.assertFalse(markers(case, ""))
            for q in case["questions"]:
                self.assertNotIn(q[4], questionnaire(case))

    def test_invalid_is_not_unknown(self):
        for value in (None, 0, ["C"] * 4, "", "AAA", "AAAAA", "ABC?", "ABC\n"):
            with self.assertRaises(ValueError):
                score(CASES["T01"], value)

    def test_malformed_codes(self):
        good = code("A")
        for value in (
            "",
            good + ".",
            good.replace("test", "wrong"),
            good.replace(".A.", ".AB."),
            good.replace("12345", "0"),
            good.replace("-12345", "--1"),
            good.replace(correct("T01"), "XXXX"),
        ):
            with self.assertRaises(ValueError):
                list(parse(value, "test"))
        for lines in ([], [" "], [good, "  " + good]):
            with self.assertRaises(ValueError):
                analyze(lines, "test", DEFAULT)

    def test_perfect_all_forms(self):
        for form in FORMS:
            rows = list(parse(code(form), "test"))
            self.assertEqual(len(rows), 8)
            self.assertTrue(all(r["perfect"] and r["ms"] == 12345 for r in rows))
        output = io.StringIO()
        with redirect_stdout(output):
            analyze([code(f) for f in FORMS], "test", DEFAULT)
        for arm in DEFAULT:
            self.assertIn(f"전체 {arm} 16 64/64 0 0 0 16 12.3 12.3", output.getvalue())


class Forms(unittest.TestCase):
    def test_balanced(self):
        for form in FORMS:
            self.assertEqual(set(dict(plan(form))), set(CASES))
            self.assertEqual(sum(dict(plan(form)).values()), 4)
        self.assertEqual(plan("A"), plan("C")[::-1])
        self.assertEqual(plan("B"), plan("D")[::-1])
        for sid in CASES:
            self.assertNotEqual(dict(plan("A"))[sid], dict(plan("B"))[sid])

    def test_reader_packet(self):
        for model in ("haiku", "sonnet"):
            data = select(ROWS, model, DEFAULT)
            for form in FORMS:
                html = survey(data, form, "test")
                payload = json.loads(html.split('id="packet">')[1].split("</script>")[0])
                self.assertEqual(set(payload), {"run", "form", "items"})
                self.assertEqual(len(payload["items"]), 8)
                for item, (sid, index) in zip(payload["items"], plan(form)):
                    self.assertEqual(set(item), {"title", "text", "questions"})
                    self.assertEqual(item["text"], data[sid][0][index])
                    self.assertEqual(item["questions"], [q[:3] for q in CASES[sid]["questions"]])
                self.assertNotIn("K-STE 읽기 실습", html)
                self.assertNotIn("innerHTML", html)

    def test_untrusted_output_is_text(self):
        data = select(ROWS, "sonnet", DEFAULT)
        original = study_id("sonnet", DEFAULT, data)
        attack = "</script><script>alert(1)</script>"
        data["T01"][0][0] = attack
        self.assertNotIn(attack, survey(data, "A", "test"))
        self.assertNotEqual(original, study_id("sonnet", DEFAULT, data))

    def test_missing_and_duplicate_texts(self):
        for rows in ([], ROWS + ROWS):
            with self.assertRaises(ValueError):
                select(rows, "sonnet", DEFAULT)
        with self.assertRaises(ValueError):
            select(ROWS, "sonnet", ["guide", "guide"])


class CustomStudy(unittest.TestCase):
    def setUp(self):
        self.example = ROOT / "pair.example.json"
        self.rows = json.loads(self.example.read_text())

    def test_two_forms(self):
        data = custom(self.rows)
        source = self.rows[0]
        for form, visible, hidden in [("A", "before", "after"), ("B", "after", "before")]:
            html = survey(data, form, "test")
            self.assertIn(source[visible], html)
            self.assertNotIn(source[hidden], html)
            self.assertNotIn(source["source"], html)
        cases = {source["id"]: source}
        self.assertEqual(next(parse("test.A.ABAC-25000", "test", cases))["perfect"], 1)
        with self.assertRaises(ValueError):
            list(parse("test.D.ABAC-25000", "test", cases))

    def test_reject_bad_custom_case(self):
        for rows in (None, [], [None], self.rows * 2, [{"id": "x"}]):
            with self.assertRaises(ValueError):
                custom(rows)
        for field, value in (
            ("source", " "),
            ("id", "전체"),
            ("before", 1),
            ("after", None),
            ("questions", []),
            ("questions", [["q", "a", "b", "A"]] * 4),
        ):
            with self.assertRaises(ValueError):
                custom([{**self.rows[0], field: value}])

    def test_cli(self):
        with TemporaryDirectory() as tmp:
            command = [sys.executable, str(ROOT / "study.py"), "--pairs", str(self.example)]
            folder = Path(tmp)
            make = command + ["make", str(folder / "forms")]
            tag = subprocess.check_output(make, text=True).split()[0]
            self.assertEqual(sorted(f.name for f in (folder / "forms").iterdir()), ["A.html", "B.html"])
            self.assertNotEqual(subprocess.run(make, capture_output=True, check=False).returncode, 0)
            answers = folder / "answers.txt"
            answers.write_text(f"{tag}.A.ABAC-12000\n{tag}.B.AABB-9000\n")
            output = subprocess.check_output(command + ["score", str(answers)], text=True)
            self.assertIn("전체 원문 1 4/4", output)
            self.assertIn("전체 수정본 1 1/4", output)


class Publication(unittest.TestCase):
    def test_install_limits(self):
        prompt = (REPO / "prompts/system-prompt.md").read_text()
        for mode in ("short", "full"):
            start, end = (f"<!-- {mode}:{side} -->" for side in ("start", "end"))
            self.assertEqual((prompt.count(start), prompt.count(end)), (1, 1))
            block = prompt.split(start)[1].split(end)[0].strip()
            self.assertTrue(block)
            label = {"short": "짧은판", "full": "전체판"}[mode]
            self.assertIn(f"| {label} | {len(block):,}자 |", prompt)
            if mode == "short":
                self.assertLessEqual(len(block), 1500)
        body = (REPO / "skills/k-ste/SKILL.md").read_text().split("---", 2)[2]
        self.assertLessEqual(len(body), 6478)

    def test_evaluated_instructions_are_published(self):
        guide = (ROOT.parent / "results/it57-focus/guide.txt").read_text()
        for path in ("README.md", "skills/k-ste/references/explain.md"):
            self.assertEqual((REPO / path).read_text().count(guide), 1)
        # 59차에서 따로 측정한 판을 61차의 기본 조합과 혼동하지 않는다.
        trial = (REPO / "prompts/explain-short.md").read_text()
        body = trial.split("<!-- short:start -->")[1].split("<!-- short:end -->")[0].strip()
        self.assertEqual(len(body), 1470)
        self.assertEqual(
            hashlib.sha256(body.encode()).hexdigest(),
            "5039dd742a7204d78cf8cf51bf1341ec6e8a802a494fabaf3da1a485713052f0",
        )
        self.assertNotIn(body, (REPO / "prompts/system-prompt.md").read_text())

    def test_local_links(self):
        files = [
            REPO / name
            for name in (
                "README.md",
                "CHANGELOG.md",
                "CONTRIBUTING.md",
                "docs/standard.md",
                "docs/glossary.md",
                "docs/install.md",
                "examples/ttl/README.md",
                "examples/read-committed/README.md",
                "examples/read-committed/response.md",
                "examples/read-committed/installed.md",
                "examples/insert-many/README.md",
                "examples/insert-many/response.md",
                "examples/insert-many/compare.md",
                "prompts/system-prompt.md",
                "prompts/explain-short.md",
                "evals/README.md",
            )
        ]
        files.extend((REPO / "skills/k-ste/references").glob("*.md"))
        for number in range(55, 92):
            files.extend((ROOT.parent / "results").glob(f"it{number}-*/*.md"))
        files.extend(ROOT.glob("*.md"))
        for path in files:
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if not link.startswith(("https:", "http:", "#")):
                    self.assertTrue((path.parent / link.split("#")[0]).exists(), (path, link))

    def test_reproduce(self):
        for folder, options, pattern in (
            ("it55-explain", [], r"combined-new\s+61\s+0\s+3\s+0\s+13 8 7 5 2 3"),
            ("it56-guide", [], r"guide all 12 12 3 6 3 "),
            ("it56-guide", ["--focus"], r"guide all 12 12 12 1 11 "),
            ("it58-transfer", [], r"guide all 16 60 1 3 1 13 13"),
            ("it59-contrast", [], r"short-new all 32 32 28 28 27 24 11 2"),
            ("it59-contrast", ["--omit", "D4"], r"short-new all 28 28 24 24 23 20 9 2"),
            ("it59-contrast", ["--scope"], r"full-new all 32 31 29 29 12 12 3 1"),
            ("it59-contrast", ["--install"], r"combined-new all 32 30 28 28 29 26 13 1"),
            ("it63-discovery", [], r"excluded sonnet 0 0 2\nPASS"),
            ("it64-guarantee", [], r"movie conclusions 5 8\nmovie all 5 6\nother 8 10\nHOLD"),
            ("it64-guarantee", ["--split"], r"movie conclusions 10 11\nmovie all 9 11\nother 9 12\nHOLD"),
            ("it64-guarantee", ["--review"], r"simple 1 2 7\ndetail 1 4 9\nHOLD"),
            ("it64-guarantee", ["--grouped"], r"movie conclusions 10 10\nmovie all 6 7\nother 16 18\nHOLD"),
        ):
            run = ROOT.parent / "results" / folder / "run.py"
            output = subprocess.check_output([sys.executable, str(run), *options, "report"], text=True)
            self.assertRegex(output, pattern)
