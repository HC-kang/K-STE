"""실험 입력, 가림 규칙, 표와 브라우저 예시를 원자료에 대조한다."""

import csv
import json
import re
import unittest
from collections import Counter

import probe as p
from run import audit, check_f12, report, technical


class Masks(unittest.TestCase):
    def test_occurrences(self):
        text = "표 잘림 / 표 잘림"
        self.assertEqual(p.locate(text, "표 잘림@2"), {7, 9, 10})
        for bad in ["표 잘림", "표@0", "표@3", "없음", "  @1"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.locate(text, bad)

    def test_do_not_join_unrelated_mentions(self):
        pairs = [({1}, {2}), ({4}, {5})]
        self.assertEqual(p.pair_state(pairs, {1, 5}), "unpaired")
        self.assertEqual(p.pair_state(pairs, {1, 2}), "both")
        self.assertEqual(p.pair_state(pairs, {1, 4}), "no_task")

    def test_equal_budget(self):
        rows = p.glyphs("## 첫째\n\n**둘**\n셋넷")
        self.assertEqual(p.budget(rows, 3), {3, 4, 9})
        self.assertEqual(p.budget(rows, 3, True), {3, 9, 13})
        self.assertEqual(p.budget(rows, 5), p.budget(rows, 5, True))
        for n in [-1, 6]:
            with self.assertRaises(ValueError):
                p.budget(rows, n)

    def test_heading_depth_and_label(self):
        src = "# 제목\n## 대상\n### 한 명\n첫째\n### 두 명\n둘째\n## 기한\n**라벨**\n**라벨** 본문"
        sections = list(p.outline(src))
        self.assertEqual(len(sections), 4)
        self.assertEqual(len(list(p.outline(src, True))), 5)
        first = sections[0][1]
        self.assertEqual(src[first.start : first.stop], "## 대상\n### 한 명\n첫째\n### 두 명\n둘째\n")
        self.assertFalse(p.locate(src, "둘째") <= set(sections[1][1]))
        self.assertEqual(list(p.outline("# 큰 제목\n본문")), [])

    def test_no_heading_guess_when_tied(self):
        src = "## 주간 담당\n임원\n## 야간 담당\n직원"
        sections = list(p.outline(src))
        pairs = [(p.locate(src, "야간"), p.locate(src, "직원"))]
        self.assertEqual(p.route("담당", src, sections, pairs, False), "unresolved")
        self.assertEqual(p.route("야간", src, sections, pairs, True), "unresolved")
        self.assertEqual(p.route("야간", src, sections, pairs, False), "both")
        self.assertEqual(p.route("주간", src, sections, pairs, False), "miss")
        self.assertEqual(p.route("누가", src, [], pairs, True), "na")

    def test_list_and_titles(self):
        src = "첫 문장. 둘째 문장.\n\n### 진도겸\n- 세 번째. 네 번째."
        spans = p.unit_ranges(src)
        self.assertEqual(
            [src[s.start : s.stop] for s in spans],
            ["첫 문장.", "둘째 문장.", "### 진도겸", "- 세 번째. 네 번째."],
        )
        for mode, raw, _ in p.legacy(src, "F12", spans):
            self.assertEqual(raw, p.old.view(src, mode, "F12"))

    def test_expected_loss(self):
        self.assertEqual(
            p.skip_states([({0}, {1})], 0.5), {"both": 0.25, "unpaired": 0.25, "no_task": 0.5}
        )
        self.assertEqual(p.skip_states([({0}, {0})], 0.5)["both"], 0.5)
        self.assertEqual(p.skip_states([({0}, {1}), ({1}, {1})], 0.5)["unpaired"], 0)
        self.assertEqual(p.skip_states([({0}, {0}), ({1}, {1})], 0.5)["both"], 0.75)
        self.assertEqual(p.skip_states([({0, 1}, {2})], 0.5)["both"], 0.125)
        for _, counts in p.intermittent([({0}, {1})], 5):
            self.assertAlmostEqual(sum(counts.values()), 1)
        with self.assertRaises(ValueError):
            p.skip_states([({0}, {1})], 1.1)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit()
        html = (p.HERE / "review.html").read_text()
        cls.data = json.loads(
            re.search('<script type="application/json" id="data">(.*?)</script>', html)[1]
        )

    def test_archived_answers(self):
        answers, lengths, _, _, rows, errors = self.result
        partial = sum((n for (mode, _, _), n in answers.items() if mode != "full"), Counter())
        self.assertEqual(partial, {"ok": 3342, "E": 5608, "wrong": 10})
        self.assertEqual(len({(m, q) for m, q, *_ in errors}), 5)
        self.assertEqual(len(rows), 92)
        self.assertEqual(sum(map(len, lengths.values())), 800)
        self.assertEqual(report(self.result), (p.HERE / "TABLES.md").read_text())

    def test_readme_quotes_the_full_and_skipped_views(self):
        readme = (p.HERE / "README.md").read_text()
        for mode, size in (("full", 6), ("skip", 3)):
            text = (p.X15 / f"views/{mode}/full-new/F12.md").read_text()
            lines = [line for line in text.splitlines() if line]
            start = lines.index("### 백여울")
            excerpt = lines[start : start + size]
            quoted = []
            for line in excerpt:
                if line.startswith("### "):
                    if quoted:
                        quoted.append(">")
                    quoted.extend([f"> **{line[4:]}**", ">"])
                else:
                    quoted.append(f"> {line}")
            self.assertIn("\n".join(quoted), readme)

    def test_calibration(self):
        calibration = self.result[2]
        self.assertEqual(sum(x.total() for x in calibration.values()), 23 * 4 * 3 * 2)
        both = sum((n for (_, state), n in calibration.items() if state == "both"), Counter())
        self.assertEqual(both, {"ok": 190, "E": 4})

    def test_technical(self):
        rows = technical()
        self.assertEqual(len(rows), 32)
        self.assertEqual(
            Counter((r["앞 250자"], r["줄 앞 250자"]) for r in rows),
            {(1, 0): 19, (1, 1): 10, (0, 0): 2, (0, 1): 1},
        )
        self.assertEqual(sum(r["줄 앞 250자 끝글자 허용"] for r in rows), 12)
        self.assertEqual(sum(r["줄 앞 250자 40자씩 줄바꿈"] for r in rows), 1)
        self.assertEqual(sum(r["소제목 있음"] for r in rows), 16)

    def test_f12(self):
        self.assertEqual(
            list(check_f12()),
            [
                ("원문", 986, "업무만", "25%", "25%", 25),
                ("이름을 반복한 글", 991, "둘 다", "50%", "0%", 30),
            ],
        )
        self.assertEqual(self.data["f12"], (p.X15 / "texts/full-new/sonnet/F12.md").read_text())
        self.assertEqual(len(list(p.outline(self.data["f12"]))), 9)
        skipped = (p.X15 / "views/skip/full-new/F12.md").read_text()
        self.assertNotIn("진도겸", skipped)
        self.assertIn("### 백여울\n- 대상 중 표를 포함한 도서 6종의 표 잘림", skipped)

    def test_boundary_pair(self):
        html = (p.HERE / "review.html").read_text()
        intro = re.search('const intro="([^"]+)"', html)[1]
        left, right = re.search(r'const rule="([^"]+)"\+word\+"([^"]+)"', html).groups()
        first, second = [left + word + right for word in ("미만", "이하")]
        self.assertEqual(len(first), 50)
        self.assertEqual(first.replace("미만", "이하"), second)
        self.assertTrue(first.endswith("그 밖에는 새 번호를 발급합니다."))
        late = [intro + " " + rule for rule in (first, second)]
        early = [rule + " " + intro for rule in (first, second)]
        self.assertEqual([len(s) for s in late + early], [91] * 4)
        self.assertEqual(late[0][:50], late[1][:50])
        self.assertNotEqual(early[0][:50], early[1][:50])
        self.assertIn('id="amount" min="1" value="50"', html)

    def test_examples(self):
        covered = set()
        for r in self.data["records"]:
            mid, v, mode, index = r["m"], r["v"], r["k"], r["q"]
            base = p.X16 if v == "bluf" else p.X15
            covered.add((mid, index))
            qs = json.loads((p.READER / f"out/verified/{mid}.json").read_text())["questions"]
            q = qs[index - 1]
            self.assertEqual((r["question"], r["gold"]), (q["q"], q[q["answer"]]))
            for reader in p.old.READERS:
                path = base / f"degraded/{mode}/{v}/{reader}/{mid}.json"
                key = json.loads(path.read_text())["answers"][index - 1]
                self.assertEqual(r["answers"][reader], q[key] if key != "E" else "판단 유보")
            self.assertIn(r["visible"], (base / f"views/{mode}/{v}/{mid}.md").read_text())
            self.assertIn(r["real"], (base / f"texts/{v}/sonnet/{mid}.md").read_text())
        self.assertEqual(covered, {(m, q) for m, q, *_ in self.result[-1]})

    def test_technical_examples(self):
        def key(r):
            return r["id"], r["model"], r["arm"]

        archive = json.loads((p.READER.parent / "results/it58-transfer/data.json").read_text())
        cases = json.loads((p.READER.parent / "transfer/cases.json").read_text())
        with (p.HERE / "technical.tsv").open() as stream:
            refs = {key(r): [r["first"], r["second"]] for r in csv.DictReader(stream, delimiter="\t")}
        states = {key(r): (r["앞 250자"], r["줄 앞 250자"]) for r in technical()}
        for row in self.data["sample"]:
            self.assertEqual(
                row["question"], next(r for r in cases if r["id"] == row["id"])["questions"][1][0]
            )
            self.assertEqual(row["text"], next(r for r in archive if key(r) == key(row))["text"])
            self.assertEqual(row["cues"], refs[key(row)])
        self.assertEqual({states[key(r)] for r in self.data["sample"]}, {(1, 1), (1, 0), (0, 1), (0, 0)})
