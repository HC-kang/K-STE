"""사람 응답 없이 배정, 자료 분리, 시간과 오답의 해석을 검증한다."""

import io
import json
import random
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import effort

DATA = (effort.HERE / "work.json").read_text()
PAIRS = effort.validate(json.loads(DATA))
TAG, _ = effort.study(PAIRS)


def response(form, speed=1, ratio=1, change=None):
    values = []
    for j, (i, item, arm) in enumerate(effort.plan(PAIRS, form)):
        # 과제 난이도, 위치, 사람별 속도가 모두 다르다. 수정본이 걸리는 시간만 일정 비율로 바꾼다.
        ms = (1000 + 500 * i + 400 * j + 100 * (item == PAIRS[i][1])) * speed
        value = f"{item['gold']}{1 - arm}0-{int(ms * (ratio if arm else 1))}"
        values.append(change(i, arm, value) if change else value)
    return ".".join([TAG, form, *values])


def evaluate(line):
    return effort.compare(effort.blocks([line], TAG, PAIRS), PAIRS)


class Design(unittest.TestCase):
    def test_crossed(self):
        for n in range(1, len(PAIRS) + 1):
            pairs = PAIRS[:n]
            a, b, c, d = [effort.plan(pairs, f) for f in effort.FORMS]
            self.assertEqual(a, c[::-1])
            self.assertEqual(b, d[::-1])
            self.assertEqual([(i, v, 1 - arm) for i, v, arm in a], b)
            self.assertEqual(len({v["id"] for _, v, _ in a}), n * 2)
            self.assertEqual(
                {(i, arm) for i, _, arm in a}, {(i, arm) for i in range(n) for arm in (0, 1)}
            )

    def test_patient_fast_readers_and_different_difficulty(self):
        rng = random.Random(59)
        for ratio in (0.5, 1, 1.5):
            for forms in ("AB", "BA", "CD", "DC"):
                for _ in range(10):
                    line = " ".join(response(f, rng.randint(1, 100), ratio) for f in forms)
                    result = evaluate(line)
                    self.assertAlmostEqual(result["time"], ratio)
                    self.assertAlmostEqual(result["right_time"], ratio)
                    self.assertEqual(result["accuracy"], 0)
                    self.assertEqual(result["reread"], -1)
                    self.assertEqual(result["right"], len(PAIRS))

    def test_one_pause_or_unknown_removes_whole_comparison_only_for_relevant_measure(self):
        def edit(i, arm, value):
            if arm and i == 0:
                return value[:2] + "1-987654323"
            if arm and i == 1:
                return value[0] + "x" + value[2:]
            return value

        result = evaluate(response("A", change=edit) + " " + response("B", speed=25))
        self.assertEqual([result[k] for k in ("blocks", "clean", "right", "known")], [4, 3, 3, 2])
        self.assertAlmostEqual(result["time"], 1)
        self.assertEqual(result["accuracy"], 0)

    def test_speed_does_not_cancel_mistakes(self):
        def guess(i, arm, value):
            return "A" + value[1:] if arm and value[0] == "C" else value

        line = " ".join(response(f, ratio=0.5, change=guess) for f in "AB")
        output = io.StringIO()
        with redirect_stdout(output):
            effort.analyze([line], TAG, PAIRS)
        self.assertIn("해석하면 안 된다", output.getvalue())
        self.assertEqual(evaluate(line)["unsupported"], 2)
        self.assertEqual(evaluate(line)["right"], 2)

    def test_one_fast_group_can_reverse_the_conclusion(self):
        lines = [
            " ".join(response(f, speed=j + 1, ratio=ratio) for f in "AB")
            for j, ratio in enumerate((0.4, 1.1, 1.1))
        ]
        result = effort.compare(effort.blocks(lines, TAG, PAIRS), PAIRS)
        self.assertLess(result["time"], 0.9)
        self.assertAlmostEqual(result["omit_group"][1], 1.1)
        self.assertAlmostEqual(result["right_omit_group"][0], (0.4 * 1.1) ** 0.5)
        for ratio in result["omit_pair"]:
            self.assertAlmostEqual(ratio, result["time"])
        output = io.StringIO()
        with redirect_stdout(output):
            effort.analyze(lines, TAG, PAIRS)
        self.assertIn("결론을 보류", output.getvalue())

    def test_one_task_can_reverse_the_conclusion(self):
        def task_effect(i, arm, value):
            if not arm:
                return value
            return value[:4] + str(int(int(value[4:]) * (0.2 if i == 1 else 1.1)))

        result = evaluate(" ".join(response(f, change=task_effect) for f in "CD"))
        self.assertIsNone(result["omit_group"])
        self.assertLess(result["time"], 0.9)
        self.assertAlmostEqual(result["omit_pair"][1], 1.1)

    def test_no_clean_timing(self):
        line = " ".join(response(f, change=lambda i, arm, v: v[:2] + "1" + v[3:]) for f in "AB")
        result = evaluate(line)
        self.assertIsNone(result["time"])
        self.assertIsNone(result["omit_pair"])
        self.assertEqual(result["accuracy"], 0)
        output = io.StringIO()
        with redirect_stdout(output):
            effort.analyze([line], TAG, PAIRS)
        self.assertIn("재독 여부를 비교할 묶음이 없다", output.getvalue())

    def test_unmatched_responses_never_paired_after_the_fact(self):
        result = effort.compare(effort.blocks([response("A"), response("B")], TAG, PAIRS), PAIRS)
        self.assertIsNone(result["time"])
        self.assertIsNone(result["accuracy"])
        self.assertEqual(result["blocks"], 0)

    def test_codes(self):
        a, b, d = [response(f) for f in "ABD"]
        for lines in [
            [],
            [a + " " + d],
            [a + " " + b + " " + d],
            [a, a],
            [a.replace(TAG, "other")],
            [a.replace(".A.", ".AB.")],
            [a + ".A00-1"],
            [a[:-3] + "z"],
            [a[: a.rfind("-") + 1] + "00"],
            [a.replace("10-", "17-")],
            [a.replace("10-", "X0-")],
        ]:
            with self.assertRaises(ValueError):
                effort.blocks(lines, TAG, PAIRS)

    def test_data_validation(self):
        for data in (None, {}, [], [[{}]], PAIRS + PAIRS, [[PAIRS[0][0]] * 2]):
            with self.assertRaises(ValueError):
                effort.validate(data)
        for key, value in (
            ("task", " "),
            ("source", None),
            ("choices", ["1", "1"]),
            ("gold", "AC"),
            ("id", "\n"),
            ("id", "전체"),
            ("task", PAIRS[1][0]["task"] + "   "),
        ):
            pairs = json.loads(DATA)
            pairs[0][0][key] = value
            with self.assertRaises(ValueError):
                effort.validate(pairs)

    def test_blind_safe_forms(self):
        pairs = json.loads(DATA)
        s = pairs[0][0]
        s["source"] = "SOURCE_MARKER"
        s["reason"] = "GOLD_EXPLANATION"
        self.assertNotEqual(effort.study(pairs)[0], TAG)
        s["after"] = "</script><script>alert(1)</script>"
        with TemporaryDirectory() as folder:
            path = Path(folder) / "forms"
            run = effort.make(path, pairs)
            with self.assertRaises(FileExistsError):
                effort.make(path, pairs)
            for f in effort.FORMS:
                html = (path / (f + ".html")).read_text()
                payload = json.loads(html.split('id="packet">')[1].split("</script>")[0])
                self.assertEqual(payload, {"run": run, "form": f, "items": effort.packet(pairs, f)})
                for forbidden in (s["source"], s["reason"], s["after"], "innerHTML", "K-STE"):
                    self.assertNotIn(forbidden, html)
                for item in payload["items"]:
                    self.assertEqual(set(item), {"choices", "task", "text"})
