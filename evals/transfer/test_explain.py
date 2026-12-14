"""설명과 재작성 경로, 근거 판정, 바뀐 조건을 외부 호출 없이 검사한다."""

import copy
import io
import runpy
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

STUDY = Path(__file__).resolve().parents[1] / "results/it70-explain"
RUN = runpy.run_path(str(STUDY / "run.py"))


class Reading(unittest.TestCase):
    def test_writer_and_reader_do_not_inherit_standard_input(self):
        reader = runpy.run_path(str(STUDY.parent / "it62-movies/collect.py"))
        # 모델 없이 두 호출의 실행 인수를 확인한다.
        for fn, args in (
            (RUN["write_one"], ("haiku", "요청", {"SKILL.md": "본문"}, "")),
            (reader["ask"], ("haiku", "요청")),
        ):
            with (
                self.subTest(fn=fn.__name__),
                patch(
                    "subprocess.check_output",
                    side_effect=subprocess.TimeoutExpired("claude", 1),
                ) as fake,
            ):
                with self.assertRaises(subprocess.TimeoutExpired):
                    fn(*args)
                self.assertEqual(fake.call_args.kwargs["stdin"], subprocess.DEVNULL)
                self.assertEqual(fake.call_args.args[0][:3], ["claude", "-p", "요청"])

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

    def test_each_round_uses_its_own_texts_and_answers(self):
        # 배포한 JSON만으로도 판정을 재현한다. 지침 해시는 Git에서 verify로 검사한다.
        study = runpy.run_path(str(STUDY / "run.py"))
        seen = set()
        for number, (_, _, topics) in study["STUDIES"].items():
            if not topics:
                continue
            with self.subTest(number=number):
                (folder,) = STUDY.parent.glob(f"it{number}-*")
                study["select_study"](number)
                rows = study["load"](folder / "data.json")["rows"]
                self.assertEqual(list(study["jobs"]()), [tuple(r["job"]) for r in rows])
                self.assertEqual(len(rows), 72)
                self.assertTrue(all(row["active"] and row["body"] for row in rows))
                cases = study["load"](folder / "cases.json")
                fresh = [
                    c
                    for c in cases.values()
                    if "probe" in c and not c.get("reminder_only")
                ]
                self.assertEqual(len(fresh), 10)
                for case in fresh:
                    self.assertNotIn(case["question"], seen)
                    seen.add(case["question"])
                    self.assertEqual(len(case["need"]), 2)
                    self.assertEqual(len(set(case["choices"])), 4)
                    self.assertIn(case["answer"], range(1, 5))
                with redirect_stdout(io.StringIO()) as out:
                    study["report"](folder, rows, check=True)
                self.assertIn("72 replies, 50 probes", out.getvalue())

    def test_extra_prs_are_scored_without_reader_trials(self):
        sample_sizes = {
            76: 8,
            77: 16,
            78: 20,
            79: 20,
            80: 20,
            81: 24,
            82: 24,
            83: 24,
            84: 24,
            85: 24,
            86: 24,
            87: 24,
            88: 24,
            89: 24,
        }
        for number, size in sample_sizes.items():
            with self.subTest(number=number):
                study = runpy.run_path(str(STUDY / "run.py"))
                study["select_study"](number, extra=True)
                (folder,) = STUDY.parent.glob(f"it{number}-*/extra")
                rows = study["load"](folder / "data.json")["rows"]
                self.assertEqual(len(rows), size)
                self.assertEqual(list(study["jobs"]()), [tuple(r["job"]) for r in rows])
                self.assertEqual(list(study["questions"](rows)), [])
                handout = study["sheet"](rows)
                self.assertEqual(len(handout["rubrics"]), size // 4)
                self.assertTrue(all(row["active"] and row["body"] for row in rows))
                with redirect_stdout(io.StringIO()) as out:
                    study["report"](folder, rows, check=True)
                self.assertIn(f"{size} replies, 0 probes", out.getvalue())

    def test_verifier_rejects_changed_grading_keys_even_when_prompts_match(self):
        study = runpy.run_path(str(STUDY / "run.py"))
        folder = STUDY.parent / "it78-target"
        for extra in (False, True):
            study["select_study"](78, extra=extra)
            name = "pr.json" if extra else "cases.json"
            cases = (folder / name).read_text()
            altered = cases.replace('"key": "', '"key": "바뀐 판정 기준 ', 1)
            self.assertNotEqual(altered, cases)
            with (
                self.subTest(extra=extra),
                patch(
                    "subprocess.check_output",
                    side_effect=[(folder / "PREREG.md").read_text(), altered],
                ) as command,
                self.assertRaisesRegex(ValueError, name),
            ):
                study["verify_registration"]()
            path = command.call_args.args[0][-1]
            self.assertTrue(path.endswith(f"/it78-target/{name}"))

    def test_all_mode_never_collects_new_answers(self):
        for action in ("collect", "probe"):
            with (
                self.subTest(action=action),
                patch("sys.argv", ["run.py", "--all", action, "--dir", "unused"]),
                patch("subprocess.check_output") as command,
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as error,
            ):
                RUN["main"]()
            self.assertEqual(error.exception.code, 2)
            command.assert_not_called()

    def test_pr_only_rounds_have_no_main_experiment(self):
        for number in (77, 79, 80, 81, 82, 83, 84, 85, 86, 87):
            study = runpy.run_path(str(STUDY / "run.py"))
            with self.assertRaisesRegex(ValueError, "별도 PR"):
                study["select_study"](number)

    def test_selection_after_a_pr_study_uses_the_original_results_directory(self):
        run = runpy.run_path(str(STUDY / "run.py"))
        run["select_study"](78, extra=True)
        self.assertEqual(len(list(run["jobs"]())), 20)
        run["select_study"](70)
        self.assertEqual(list(run["jobs"]()), list(RUN["jobs"]()))
        self.assertEqual(run["sheet"]([]), RUN["sheet"]([]))

    def test_explicit_reference_is_only_for_new_explanations(self):
        study = runpy.run_path(str(STUDY / "run.py"))
        with patch.dict(
            study["inputs"].__globals__,
            {
                "package": lambda _: {},
                "instructions": lambda: "상시 지침",
            },
        ):
            for number in (90, 91):
                study["select_study"](number)
                named = [
                    job
                    for job in study["jobs"]()
                    if study["inputs"](job)[1].startswith(study["NAMED"])
                ]
                self.assertEqual(len(named), 40)
                self.assertTrue(all(job[0] == "skill" for job in named))
            study["select_study"](89)
            for job in study["jobs"]():
                self.assertTrue(study["inputs"](job)[1].startswith(study["PREFIX"]))

    def test_install_guide_uses_observed_baseline_and_tested_instructions(self):
        guide = (STUDY.parents[2] / "docs/install.md").read_text()
        self.assertIn(RUN["ROUTE"], guide)
        self.assertIn(RUN["NAMED"], guide)
        calls = {"skill": [], "file": []}
        for number, (name, _, topics) in RUN["STUDIES"].items():
            if not topics or number > 90:
                continue
            folder = STUDY.parent / f"it{number}-{name}"
            cases = RUN["load"](folder / "cases.json")
            for row in RUN["load"](folder / "data.json")["rows"]:
                setup, key, _, arm = row["job"]
                if setup == "skill" and arm == "before" and "need" in cases[key]:
                    self.assertTrue(row["active"] and row["body"])
                    target = "file" if number == 90 else "skill"
                    calls[target].append("references/explain.md" in row["read"])
        self.assertEqual(calls["skill"], [False] * 200)
        self.assertEqual(calls["file"], [True] * 20)

    def test_explicit_reference_rejects_edits_to_other_skill_files(self):
        study = runpy.run_path(str(STUDY / "run.py"))
        study["select_study"](90)
        verify = study["verify_registration"]
        with (
            patch.dict(
                verify.__globals__,
                {
                    "package": lambda rev: {
                        "references/explain.md": rev,
                        "SKILL.md": rev,
                    }
                },
            ),
            self.assertRaisesRegex(ValueError, "설명 파일만"),
        ):
            verify()

    def test_direct_trial_preserves_product_code_and_observations(self):
        for number in (90, 91):
            study = runpy.run_path(str(STUDY / "run.py"))
            study["select_study"](number)
            verify = study["verify_registration"]
            folder = verify.__globals__["HERE"]
            originals = [
                (folder / name).read_text()
                for name in (
                    "PREREG.md",
                    "cases.json",
                    "check-facts.sh",
                    "observed.txt",
                )
            ]
            originals[-1] += "extra row\n"
            with (
                self.subTest(number=number),
                patch.dict(
                    verify.__globals__,
                    {"package": lambda rev: {"references/explain.md": rev}},
                ),
                patch("subprocess.check_output", side_effect=originals),
                self.assertRaisesRegex(ValueError, "observed.txt"),
            ):
                verify()

    def test_first_choice_does_not_count_as_a_number_only_response(self):
        records = RUN["load"](STUDY / "probe.json")["rows"]
        rows = RUN["load"](STUDY / "data.json")["rows"]
        strict = RUN["quiz_results"](STUDY, rows)
        invalid = {tuple(r["job"]) for r in records if len(r["text"].strip()) > 1}
        self.assertTrue(invalid)
        self.assertTrue(all(not strict[key] for key in invalid))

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
        for attr in ("AG", "R"):
            changed = copy.deepcopy(totals)
            changed["reminder-after"][attr] += 1
            self.assertFalse(RUN["thresholds"](changed)["stable"])
        after["rewrite"] = 3
        self.assertFalse(RUN["thresholds"](totals)["route"])
        after["rewrite"] = 4
        after["wrong_route"] += 1
        self.assertFalse(RUN["thresholds"](totals)["route"])

        study = runpy.run_path(str(STUDY / "run.py"))
        study["select_study"](90)
        after["wrong_route"] = 0
        after["explain"] = 20
        self.assertFalse(study["thresholds"](totals)["route"])
        totals["skill-before"]["explain"] = 20
        self.assertTrue(study["thresholds"](totals)["route"])
        totals["reminder-after"]["wrong_route"] = 1
        self.assertFalse(study["thresholds"](totals)["route"])

    def test_published_first_pair_keeps_the_model_text(self):
        for study, case in [
            (STUDY, "ru"),
            (STUDY.parent / "it71-conditions", "ledger"),
            (STUDY.parent / "it72-routing", "median"),
            (STUDY.parent / "it73-first", "join"),
            (STUDY.parent / "it74-scope", "array"),
            (STUDY.parent / "it75-state", "copy"),
            (STUDY.parent / "it76-pr", "tags"),
            (STUDY.parent / "it78-target", "range"),
            (STUDY.parent / "it88-subject", "update"),
            (STUDY.parent / "it89-preserve", "returning"),
            (STUDY.parent / "it90-reference", "stockchange"),
            (STUDY.parent / "it91-focusref", "bucket"),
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
        alternate["select_study"](71)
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

    def test_ledger_inputs_and_quoted_answers(self):
        repo = STUDY.parents[2]
        folder = repo / "examples/read-committed"
        records = RUN["load"](folder / "answers.json")
        first, second = records["trials"]
        cases = RUN["load"](STUDY.parent / "it71-conditions/cases.json")
        self.assertEqual(first["request"], RUN["request"](cases["ledger"]))
        self.assertEqual(
            first["request"].replace(
                "그 다음 조회용 트랜잭션에서 Bob의 잔액을 읽었다.",
                "이체가 확정된 뒤 Bob의 잔액을 읽었다. 두 잔액은 같은 조회용 트랜잭션에서 읽었다.",
            ),
            second["request"],
        )
        report = (folder / "response.md").read_text()
        readme = (repo / "README.md").read_text()
        self.assertEqual(report.count(first["request"]), 1)
        named = RUN["NAMED"] + second["request"].removeprefix(RUN["PREFIX"])
        self.assertEqual(readme.count(named), 1)
        for trial in records["trials"]:
            for alias, row in zip(("haiku", "sonnet"), trial["answers"], strict=True):
                self.assertEqual(row["job"], ["ledger", alias])
                self.assertTrue(row["active"] and row["body"])
                self.assertIn("references/explain.md", row["read"])
                self.assertEqual(row["retries"], 0)
                quote = "\n".join(
                    ("> " + line).rstrip() for line in row["text"].splitlines()
                )
                self.assertIn(quote, report)

    def test_named_explanation_requests_and_answers(self):
        for base, revision in (
            (STUDY.parent / "it90-reference/ledger", RUN["STUDIES"][90][1]),
            (
                STUDY.parents[2] / "examples/read-committed/installed",
                RUN["REVS"]["before"],
            ),
        ):
            with self.subTest(revision=revision):
                self.check_ledger(base, revision)

    def check_ledger(self, base, revision):
        ledger = RUN["load"](base.with_suffix(".json"))
        original, named = ledger["trials"]
        prior = RUN["load"](STUDY.parents[2] / "examples/read-committed/answers.json")
        self.assertEqual(original["request"], prior["trials"][1]["request"])
        self.assertEqual(
            named["request"],
            RUN["NAMED"] + original["request"].removeprefix(RUN["PREFIX"]),
        )
        self.assertEqual(ledger["skill"], revision)
        report = base.with_suffix(".md").read_text()
        for trial in ledger["trials"]:
            self.assertEqual(report.count(trial["request"]), 1)
            for alias, row in zip(RUN["MODELS"], trial["answers"], strict=True):
                self.assertEqual(row["job"], ["ledger", alias])
                self.assertTrue(row["active"] and row["body"])
                self.assertEqual(row["retries"], 0)
                expected = ["references/explain.md"] if trial is named else []
                self.assertEqual(row["read"], expected)
                quote = "\n".join(
                    ("> " + line).rstrip() for line in row["text"].splitlines()
                )
                self.assertIn(quote, report)

    def test_pr_from_project_notes_preserves_original_and_revised_requests(self):
        folder = STUDY.parent / "it85-retain"
        records = RUN["load"](folder / "memo.json")
        original, verify, why, named, ledger = records["trials"]
        self.assertEqual(
            original["request"].replace("- 예비 시험 중", "- 변경 계기. 예비 시험 중"),
            why["request"],
        )
        self.assertEqual(
            verify["request"].replace(
                "두 요청에서 명령을 호출하지 않는지 검사 통과",
                "검사한 두 요청은 --all collect와 --all probe. "
                "두 요청에서 외부 명령을 호출하지 않는지 검사 통과",
            ),
            named["request"],
        )
        requests = (STUDY.parent / "it90-reference/ledger.md").read_text()
        self.assertIn(ledger["request"], requests)
        report = (folder / "RESULTS.md").read_text()
        for sample in (verify, named):
            self.assertIn("> " + sample["request"].splitlines()[-1], report)
            self.assertIn("> " + sample["answers"][0]["text"].splitlines()[-1], report)
        for trial in records["trials"]:
            reference = "explain" if trial["type"] == "ledger" else "genres"
            for alias, row in zip(RUN["MODELS"], trial["answers"], strict=True):
                self.assertEqual(row["job"], [trial["type"], alias])
                self.assertTrue(row["active"] and row["body"])
                self.assertEqual(row["read"], [f"references/{reference}.md"])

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
