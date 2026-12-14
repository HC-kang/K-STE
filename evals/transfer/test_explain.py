"""설명과 재작성 경로, 근거 판정, 바뀐 조건을 외부 호출 없이 검사한다."""

import copy
import runpy
import unittest
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "results/it70-explain"
RUN = runpy.run_path(str(STUDY / "run.py"))


class Reading(unittest.TestCase):
    def test_only_successful_read_of_installed_reference_counts(self):
        root = Path("/tmp/isolated/.claude/skills/k-ste").resolve()
        name = "references/explain.md"
        files = {"SKILL.md": "---\nname: k-ste\n---\nbody", name: "# 설명"}
        init = {
            "type": "system",
            "subtype": "init",
            "model": "test",
            "skills": ["k-ste"],
            "tools": ["Skill", "Read"],
            "mcp_servers": [],
        }
        result = {"type": "result", "result": "답", "is_error": False}

        def run(path, key="f", error=False, text="# 설명"):
            events = [
                init,
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "name": "Read",
                                "id": "f",
                                "input": {"file_path": str(path)},
                            }
                        ]
                    },
                },
                {
                    "type": "user",
                    "message": {
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": key,
                                "is_error": error,
                                "content": text,
                            }
                        ]
                    },
                },
                result,
            ]
            return RUN["trace"](events, root, files)["read"]

        self.assertEqual(run(root / name), [name])
        self.assertFalse(run(root.parent / name))
        self.assertFalse(run(root / name, key="wrong"))
        self.assertFalse(run(root / name, error=True))
        self.assertFalse(run(root / name, text=""))

    def test_blind_review_and_transfer_separate_the_inputs(self):
        rows = [{"job": list(j), "text": "답변 본문"} for j in RUN["jobs"]()]
        handout = RUN["sheet"](rows)
        self.assertEqual(len(handout["texts"]), 72)
        for record in handout["texts"].values():
            self.assertEqual(set(record), {"case", "text"})
        for case in handout["rubrics"].values():
            self.assertFalse(set(case) & {"choices", "answer", "probe"})
        questions = list(RUN["questions"](rows))
        self.assertEqual(len(questions), 50)
        self.assertEqual(sum("답변 본문" in args[1] for _, args in questions), 40)
        for job, (_, prompt) in questions:
            case = RUN["CASES"][job[0]]
            self.assertIn(case["probe"], prompt)
            self.assertNotIn(case["facts"], prompt)
            self.assertNotIn(case["key"], prompt)
            self.assertNotIn(case["probe"], RUN["request"](case))

    def test_disagreement_needs_a_reason_before_counting(self):
        rows = [{"job": ["skill", "ru", "haiku", "before"]}]
        a = {"01": ["DD", ""]}
        b = {"01": ["ID", "합계는 직접 구해야 한다."]}
        self.assertEqual(RUN["conflicts"](rows, a, b), {"01"})
        for decisions in ({}, a, {"01": ["ZZ", "미정"]}):
            with self.assertRaises(ValueError):
                RUN["resolve"](rows, a, b, decisions)
        self.assertEqual(RUN["resolve"](rows, a, b, b), b)

    def test_loading_a_file_is_not_an_explanation_gain(self):
        baseline = {
            "explain": 1,
            "wrong_route": 0,
            "rewrite": 4,
            "AG": 0,
            "M": 1,
            "X": 1,
            "R": 0,
            "D": 32,
            "pass": 14,
        }
        totals = {
            k: baseline.copy()
            for k in (
                "skill-before",
                "skill-after",
                "reminder-before",
                "reminder-after",
            )
        }
        after = totals["skill-after"]
        after["explain"] = 16
        self.assertEqual(
            RUN["thresholds"](totals), {"route": True, "stable": True, "gain": False}
        )
        after["D"] += 3
        self.assertTrue(RUN["thresholds"](totals)["gain"])
        for attr in ("AG", "M", "X", "R"):
            changed = copy.deepcopy(totals)
            changed["skill-after"][attr] += 1
            self.assertFalse(RUN["thresholds"](changed)["stable"])
        after["wrong_route"] += 1
        self.assertFalse(RUN["thresholds"](totals)["route"])

    def test_published_first_pair_keeps_the_model_text(self):
        for study, case in [
            (STUDY, "ru"),
            (STUDY.parent / "it71-conditions", "ledger"),
            (STUDY.parent / "it72-routing", "median"),
        ]:
            rows = RUN["load"](study / "data.json")["rows"]
            result = (study / "RESULTS.md").read_text()
            for arm in ("before", "after"):
                (row,) = (r for r in rows if r["job"] == ["skill", case, "haiku", arm])
                quoted = "\n".join(
                    ("> " + line).rstrip() for line in row["text"].splitlines()
                )
                self.assertIn(quoted, result)

    def test_repeat_cases_are_not_new_questions(self):
        alternate = runpy.run_path(str(STUDY / "run.py"))
        alternate["use_conditions"]()
        rows = [{"job": list(j), "text": "본문"} for j in alternate["jobs"]()]
        self.assertEqual(len(rows), 72)
        self.assertTrue(
            all(r["job"][0] == "reminder" for r in rows if r["job"][1] == "partition")
        )
        prompts = list(alternate["questions"](rows))
        self.assertEqual(len(prompts), 50)
        self.assertNotIn("partition", {key[0] for key, _ in prompts})
        for key in ("pr", "partition", "edit"):
            old = RUN["request"](RUN["CASES"][key])
            job = ("reminder", key, "haiku", "before")
            self.assertEqual(alternate["inputs"](job)[1], old)

        ledger = alternate["inputs"](("skill", "ledger", "haiku", "after"))[1]
        readme = (STUDY.parents[2] / "README.md").read_text()
        self.assertEqual(readme.count(ledger), 1)

    def test_two_reads_and_a_transfer(self):
        folder = STUDY.parents[2] / "examples/read-committed"
        records = (folder / "observed.txt").read_text().splitlines()
        initial = (500, 300)
        final = (initial[0] - 100, initial[1] + 100)
        expected = [
            ("Read Committed", "Alice first", initial[0], final[1]),
            ("Read Committed", "Bob first", initial[1], final[0]),
            ("Repeatable Read", "Alice first", initial[0], initial[1]),
        ]
        self.assertEqual(len(records), 8)
        self.assertEqual(records[1], "before|500|300|800")
        for i, (mode, order, first, last) in enumerate(expected):
            self.assertEqual(
                records[2 * i + 2], f"{mode}|{order}|{first}|{last}|{first + last}"
            )
            self.assertEqual(records[2 * i + 3], "after|400|400|800")
