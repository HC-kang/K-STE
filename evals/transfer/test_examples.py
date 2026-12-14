"""사용자 점수와 무관한 설명의 논리, 계산, 조건 비교를 별도 구현으로 대조한다."""

import itertools
import json
import operator
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from measure import load_cases, score

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HTML = (REPO / "docs" / "try.html").read_text()


class Examples(unittest.TestCase):
    def test_readme_inline_examples(self):
        readme = (REPO / "README.md").read_text()
        self.assertNotRegex(readme, r"\]\((?!https?://)[^)]*\.html(?:#|\))")
        # 원문이 두 곳에 있거나 고친 글이 여러 문단이어도 각 절을 끝까지 검사한다.
        sections = readme.split("\n## ")
        pairs = {}
        for section in sections:
            if "**AS-IS**" not in section:
                continue
            before, after = section.split("**TO-BE** K-STE\n\n")
            citations = before.split("**AS-IS** ")[1]
            links = re.findall(r"\]\((https://[^)]+#[^)]+)\)", citations)
            quotes = re.findall(r"^> (.+)$", citations, re.MULTILINE)
            self.assertTrue(quotes)
            self.assertEqual(len(links), len(quotes))
            # 실행 결과, 출처와 각주는 개선문에 포함하지 않는다.
            revision = re.split(r"\n\n(?=\[|\*\*|AS-IS)", after)[0]
            self.assertNotRegex(revision, r"(?m)^>")
            self.assertIn("\n\n", revision)
            for url, original in zip(links, quotes):
                slug = url.split("#")[0].rstrip("/").split("/")[-1]
                self.assertNotIn(slug, pairs)
                pairs[slug] = original, revision
        self.assertEqual(readme.count("**AS-IS**"), readme.count("**TO-BE**"))
        for slug, terms in (
            ("db.collection.insertmany", ("13",)),
            ("insert", ("true", "false")),
            ("duplicate-detection", ("MessageId", "GUID")),
            ("retryable-writes", ("MongoDB 6.1", "NoWritesPerformed")),
            ("conceptual-resilient-sdk-applications", ("SDK", "알 수 없습니다")),
        ):
            original, revision = pairs[slug]
            self.assertNotEqual(original, revision)
            for term in terms:
                self.assertIn(term, original)
                self.assertIn(term, revision)

    def test_insert_many_example_evidence(self):
        folder = REPO / "examples/insert-many"
        readme = (REPO / "README.md").read_text()
        lines = (folder / "observed.jsonl").read_text().splitlines()
        info, default, unordered = map(json.loads, lines)
        movies = info["movies"]
        self.assertIn("MongoDB " + info["server"], readme)
        self.assertEqual([m["_id"] for m in movies], [13, 13, 14])
        for index, movie in enumerate(movies, 1):
            self.assertIn(f"| {index} | {movie['title']} | {movie['_id']} |", readme)
        self.assertEqual(default["options"], {})
        self.assertEqual(unordered["options"], {"ordered": False})
        self.assertEqual(default["stored"], movies[:1])
        # ordered=false이면 같은 13번을 쓰는 두 영화 중 어느 쪽도 먼저 저장될 수 있다.
        self.assertIn(unordered["stored"], [[movies[i], movies[2]] for i in (0, 1)])
        self.assertIn("| 영화 | 기본 설정 | `ordered: false` |", readme)
        rows = {m["title"]: [m["title"]] for m in movies}
        for result in (default, unordered):
            self.assertEqual(result["code"], 11000)
            self.assertEqual(result["insertedCount"], len(result["stored"]))
            failed = result["failedTitles"]
            self.assertEqual(failed, [m["title"] for m in movies[:2] if m not in result["stored"]])
            statuses = {m["title"]: "저장" for m in result["stored"]}
            statuses.update({title: "중복 오류" for title in failed})
            for title, row in rows.items():
                row.append(statuses.get(title, "시도하지 않음"))
        for row in rows.values():
            self.assertIn("| " + " | ".join(row) + " |", readme)

    def test_mongo_example_evidence(self):
        folder = REPO / "examples/ttl"
        info, *records = map(json.loads, (folder / "observed.jsonl").read_text().splitlines())
        self.assertEqual(info["index"]["key"], {"createdAt": 1})
        self.assertEqual(info["index"]["expireAfterSeconds"], 60)
        self.assertEqual([len(r["rows"]) for r in records], [2, 2, 2, 0])
        dates = {row["createdAt"] for r in records for row in r["rows"]}
        self.assertEqual(len(dates), 1)
        self.assertEqual([r["elapsedMs"] // 1000 for r in records[:3]], [0, 50, 61])
        for i, record in enumerate(records[:3]):
            flags = {row["_id"]: row.get("updated") for row in record["rows"]}
            self.assertEqual(flags, {"edited": True if i else None, "untouched": None})
        explanation = (folder / "README.md").read_text()
        for r in records:
            self.assertIn(f"| {r['elapsedMs'] / 1000:.3f}초 |", explanation)
        page = (REPO / "docs/ttl.html").read_text()
        for r in records[-2:]:
            self.assertIn(f"{r['elapsedMs'] / 1000:.3f}초", page)
        self.assertIn((HERE.parent / "results/it57-focus/guide.txt").read_text(), page)

    def test_weighted_rates(self):
        def calculate(items):
            return sum(count * percent // 100 for count, percent in items)

        self.assertEqual(calculate([(900, 2), (100, 8)]), 26)
        self.assertEqual(calculate([(900, 1), (100, 7)]), 16)
        self.assertEqual(calculate([(100, 1), (900, 7)]), 64)
        guide = (HERE.parent / "results/it57-focus/guide.txt").read_text()
        self.assertEqual(HTML.count(guide), 1)

    def test_converse(self):
        # 좌석 번호가 보였다고 가정하고 두 표현이 허용하는 결제 상태를 열거한다.
        cases = list(itertools.product([True, False], repeat=2))
        self.assertEqual({paid for paid, shown in cases if (not paid or shown) and shown}, {False, True})
        self.assertEqual({paid for paid, shown in cases if (not shown or paid) and shown}, {True})

    def test_correct_reader_missed_bad_claim(self):
        case = load_cases()["T05"]
        rows = json.loads((HERE.parent / "results/it58-transfer/data.json").read_text())
        [record] = [r for r in rows if (r["id"], r["arm"], r["model"]) == ("T05", "clarity", "haiku")]
        self.assertEqual(score(case, record["answers"])["correct"], 4)
        quote = "후보 6~20위에 있는 문서는 점수가 높아도 최종 결과에 나타나지 않습니다."
        self.assertIn(quote, record["text"])
        self.assertIn(quote, HTML)
        # 검색어 횟수와 관련도 점수에 동점이 없는 반례를 실제로 정렬한다.
        for selected in range(6, 25):
            docs = [(25 - i, 100 if i == selected else 25 - i, i) for i in range(1, 25)]
            candidates = sorted(docs, reverse=True)[:20]
            result = sorted(candidates, key=lambda d: d[1], reverse=True)[:5]
            self.assertEqual(result[0][2] == selected, selected <= 20)

    def test_replica_intersections(self):
        replicas = range(5)
        for size in range(1, 6):
            seen = [
                len(set(a) & set(b))
                for n in (3, 4, 5)
                for a in itertools.combinations(replicas, n)
                for b in itertools.combinations(replicas, size)
            ]
            self.assertEqual(min(seen), max(0, size - 2))


@unittest.skipUnless(shutil.which("node"), "수치 조건 비교에는 Node.js가 필요하다.")
class Bounds(unittest.TestCase):
    @staticmethod
    def compare(pairs):
        # 브라우저가 쓰는 두 순수 함수만 꺼낸다. 정답은 Python에서 직접 값을 열거해 구한다.
        code = HTML[HTML.index("const scale=") : HTML.index("function bounds()")]
        code += """
        const pairs=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
        console.log(JSON.stringify(pairs.map(([a,b])=>difference(interval(a),interval(b)))));
        """
        return json.loads(
            subprocess.check_output(["node", "-e", code], input=json.dumps(pairs), text=True)
        )

    def test_all_integer_threshold_pairs(self):
        ops = {
            "미만": operator.lt,
            "이하": operator.le,
            "이내": operator.le,
            "이상": operator.ge,
            "초과": operator.gt,
        }
        conditions = [(f"{n}건 {op}", n, fn) for n in range(10) for op, fn in ops.items()]
        pairs, expected = [], []
        for (a, n, f), (b, m, g) in itertools.product(conditions, repeat=2):
            pairs.append([a, b])
            first = next((x for x in range(11) if f(x, n) != g(x, m)), None)
            expected.append(
                {"same": True}
                if first is None
                else {"same": False, "x": first, "before": f(first, n), "after": g(first, m)}
            )
        self.assertEqual(self.compare(pairs), expected)

    def test_units_and_invalid_text(self):
        actual = self.compare(
            [
                ["24시간 미만", "24시간 이내"],
                ["1시간 이상", "60분 초과"],
                ["3분 이하", "181초 미만"],
                ["0초 미만", "0건 미만"],
                ["1회 이하", "2명 미만"],
                ["어제까지", "오늘부터"],
                ["3.5개 미만", "4개 이하"],
                ["", "3시간 이상"],
                ["999999999시간 초과", "999999999시간 이상"],
                ["-1개 초과", "0개 이상"],
            ]
        )
        self.assertEqual(
            actual[:3],
            [
                {"same": False, "x": 86400, "before": False, "after": True},
                {"same": False, "x": 3600, "before": True, "after": False},
                {"same": True},
            ],
        )
        self.assertEqual(actual[3:8], [None] * 5)
        self.assertEqual(
            actual[8], {"same": False, "x": 999999999 * 3600, "before": False, "after": True}
        )
        self.assertIsNone(actual[9])


class Contrast(unittest.TestCase):
    def test_trials_still_have_pairs(self):
        for folder in ("it59-contrast", "it60-scope", "it61-install"):
            data = HERE.parent / "results" / folder
            cases = json.loads((data / "cases.json").read_text())
            self.assertEqual(len(cases), 8)
            self.assertEqual(len({r["id"] for r in cases}), 8)
            for c in cases:
                if "change" in c:
                    self.assertEqual(sum(v.count("{}") for v in c["facts"]), 1)
                    self.assertEqual(len(set(c["change"])), 2)
                else:
                    self.assertEqual(len(set(c["question"])), 2)
                for k in ("why", "extras", "answer"):
                    self.assertEqual(len(c[k]), 2)
                self.assertTrue(all(c["facts"]))
                if folder == "it61-install":
                    self.assertTrue(c["allow"].strip())
