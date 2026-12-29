"""사용자 점수와 무관한 설명의 논리, 계산, 조건 비교를 별도 구현으로 대조한다."""

import hashlib
import html
import itertools
import json
import operator
import re
import runpy
import shutil
import subprocess
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from measure import load_cases, score

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
HTML = (REPO / "docs" / "try.html").read_text()


class Examples(unittest.TestCase):
    def test_discovery_requires_successful_call(self):
        trace = runpy.run_path(str(HERE.parent / "results/it63-discovery/run.py"))["trace"]
        init = {"type": "system", "subtype": "init", "skills": ["k-ste"], "model": "m", "mcp_servers": []}
        result = {"type": "result", "result": "ok", "is_error": False}
        call = {"type": "tool_use", "name": "Skill", "id": "one", "input": {"skill": "k-ste"}}
        request = {"type": "assistant", "message": {"content": [call]}}
        for call_id, error, expected in [("one", False, 1), ("other", False, 0), ("one", True, 0)]:
            reply = {"type": "tool_result", "tool_use_id": call_id, "is_error": error}
            event = {"type": "user", "message": {"content": [reply]}}
            counts = trace([init, request, event, result])
            self.assertEqual((counts["calls"], counts["success"]), (1, expected))
        with self.assertRaises(ValueError):
            trace([init, request])

    def test_readme_inline_examples(self):
        readme = (REPO / "README.md").read_text()
        self.assertNotRegex(readme, r"\]\((?!https?://)[^)]*\.html(?:#|\))")
        self.assertIn("](#실제로-비교해보기)", readme)
        _, heading, remainder = readme.partition("\n## 실제로 비교해보기\n")
        self.assertTrue(heading)
        comparison = remainder.split("\n## ", 1)[0]
        cases = comparison.split("\n### ")[1:]
        labels = re.findall(r"(?m)^\*\*(한국어판|추정을 채운 한국어판|개선안)\*\*$", readme)
        self.assertEqual(labels, ["한국어판", "추정을 채운 한국어판", "개선안"] * len(cases))
        pairs = {}
        for number, case in enumerate(cases, 1):
            title, body = case.split("\n", 1)
            with self.subTest(case=title):
                self.assertTrue(title.startswith(f"{number}. "))
                self.assertNotRegex(body, r"(?m)^\|")
                # 세 인용문 사이에 다른 설명이나 출처가 끼면 비교가 끊긴다.
                _, text = body.split("\n**한국어판**\n\n")
                original, text = text.split("\n\n**추정을 채운 한국어판**\n\n")
                inferred, text = text.split("\n\n**개선안**\n\n")
                revision, references = text.split("\n\n", 1)
                # 추정은 괄호로 끼우기만 한다. 지우면 한국어판과 글자까지 같아야 한다.
                self.assertRegex(inferred, r"<mark>\([^<>]+\)</mark>")
                self.assertEqual(re.sub(r"<mark>\([^<>]+\)</mark>", "", inferred), original)
                for block in (original, inferred, revision):
                    self.assertRegex(block, r"^> [^\n]+\n>\n> [^\n]+$")
                urls = re.findall(r"\]\((https://[^)]+)\)", references)
                self.assertGreaterEqual(len(urls), 2)
                # 앞의 두 링크는 한국어판 문단 순서다. 나머지는 예제와 보충 자료다.
                for url, paragraph in zip(urls, original.split("\n>\n")):
                    slug = url.split("#")[0].rstrip("/").split("/")[-1]
                    self.assertNotIn(slug, pairs)
                    pairs[slug] = paragraph, revision
        for slug, terms in (
            ("db.collection.insertmany", ("13",)),
            ("insert", ("true", "false")),
            ("enable-duplicate-detection", ("큐", "토픽")),
            ("duplicate-detection", ("MessageId", "GUID")),
            ("conceptual-resilient-sdk-applications", ("SDK", "알 수 없습니다")),
            ("Idempotent", ("멱등성",)),
            ("resilient-application", ("한 번",)),
            ("retryable-writes", ("MongoDB 6.1", "NoWritesPerformed")),
        ):
            paragraph, revision = pairs[slug]
            self.assertNotIn(paragraph, revision)
            for term in terms:
                self.assertIn(term, paragraph)
                self.assertIn(term, revision)

    def test_site_matches_readme(self):
        """소개 페이지는 README와 57차 기록을 그대로 옮긴다. 한쪽만 고치면 멈춘다."""
        readme = (REPO / "README.md").read_text()
        page = (REPO / "docs/index.html").read_text()

        def text(fragment):
            return html.unescape(re.sub(r"<[^>]+>", "", fragment))

        def paragraphs(fragment):
            return [text(p) for p in re.findall(r"(?s)<p>(.*?)</p>", fragment)]

        def quote(block, drop=""):
            return [re.sub(drop + r"</?mark>|`", "", line[2:]) for line in block.split("\n>\n")]

        section = readme.split("\n## 실제로 비교해보기\n", 1)[1].split("\n## ", 1)[0]
        cases = section.split("\n### ")[1:]
        shown = page.split('<div class="case"')[1:]
        self.assertEqual(len(shown), len(cases))
        for source, block in zip(cases, shown):
            title, body = source.split("\n", 1)
            body = re.sub(r"</?details>\n|<summary>.*?</summary>\n", "", body).strip()
            setting, body = body.split("\n\n**한국어판**\n\n")
            original, body = body.split("\n\n**추정을 채운 한국어판**\n\n")
            inferred, body = body.split("\n\n**개선안**\n\n")
            revision, note, links = body.split("\n\n")[:3]
            with self.subTest(case=title):
                heading = re.search(r"<h3>(.*?)</h3>", block)[1]
                self.assertEqual(text(heading), title.split(". ", 1)[1])
                for name, expected in (("setting", setting), ("note", note)):
                    found = re.search(rf'(?s)<p class="{name}">(.*?)</p>', block)[1]
                    self.assertEqual(text(found), expected.replace("`", ""))
                korean = re.search(r'(?s)<blockquote class="text ko">(.*?)</blockquote>', block)[1]
                self.assertEqual(paragraphs(korean), quote(inferred))
                self.assertEqual(paragraphs(re.sub(r"(?s)<mark>.*?</mark>", "", korean)), quote(original))
                revised = re.search(r'(?s)<div class="text revised">(.*?)</div>', block)[1]
                self.assertEqual(paragraphs(revised), quote(revision))
                expected = [
                    (label.replace("`", ""), url if url.startswith("http")
                     else "https://github.com/HC-kang/K-STE/blob/main/" + url)
                    for label, url in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", links)
                ]
                found = re.findall(r'<li><a href="([^"]+)">(.*?)</a></li>', block)
                self.assertEqual([(text(label), html.unescape(url)) for url, label in found], expected)

        # 번역 표는 인용의 일부만 잘라 쓴다. 자른 자리까지 고정한다.
        rows = [tuple(map(text, row)) for row in re.findall(
            r"(?s)<tr><td[^>]*>(.*?)</td><td[^>]*>(.*?)</td><td[^>]*>(.*?)</td></tr>", page)]
        self.assertEqual(rows, [
            ("without a single write being performed", "단일 쓰기를 수행하지 않고", "문서를 한 건도 저장하지 못했을 때만"),
            ("return without inserting any remaining documents", "나머지 문서를 삽입하지 않고 반환합니다", "첫 오류가 나면 작업이 끝나기 때문에"),
            ("The MessageId can always be a GUID", "항상 MessageId GUID일 수 있지만", "MessageId에 고유 식별자(GUID)를 써도 되지만"),
            ("continue inserting the remaining documents", "나머지 문서를 계속 삽입합니다", "입력 순서를 보장하지 않으므로 13번으로 The Dark Knight가 저장될 수도 있습니다"),
            ("the SDKs do not retry because these operations are not idempotent", "이러한 작업이 idempotent가 아니므로 SDK는 다시 시도하지 않습니다", "재고를 10대 늘리는 요청에는 멱등성이 없으므로"),
        ])
        english = text(" ".join(re.findall(r'(?s)<blockquote class="text en".*?</blockquote>', page)))
        bare = re.sub(r"<mark>[^<]*</mark>|`", "", section)
        for source, korean, revised in rows:
            self.assertIn(source, english)
            self.assertIn(korean, bare)
            self.assertIn(revised, bare)

        # 카드 수와 글로 쓴 통과 수를 57차 기록의 표와 대조한다.
        record = (HERE.parent / "results/it57-focus/RESULTS.md").read_text()
        passed = [int(re.search(rf"(?m)^\| {arm} \|.*\| (\d+)/12 \|$", record)[1]) for arm in ("한 줄", "다섯 줄")]
        self.assertIn(f"한 줄 지시로 썼을 때 12편 중 {passed[0]}편, 위의 다섯 줄 지침으로 썼을 때 12편 중 {passed[1]}편이었다", readme)
        proof = page.split('id="proof"', 1)[1].split("</section>", 1)[0]
        tally = re.findall(r'(?s)<ul aria-hidden="true">.*?</ul>', proof)
        self.assertEqual([(u.count('<li class="pass">'), u.count("<li")) for u in tally], [(n, 12) for n in passed])
        counts = re.findall(r"(\d+)편 중 (\d+)편이", text(proof))
        self.assertEqual(counts, [("12", str(n)) for n in (passed[1], *passed)])
        models = dict(re.findall(r"(?m)^\| (Haiku|Sonnet) \| (\d/6 \| \d/6) \|$", record))
        (h1, h2), (s1, s2) = (re.findall(r"(\d)/6", models[m]) for m in ("Haiku", "Sonnet"))
        self.assertIn(f"Haiku가 6편 중 {h1}편에서 {h2}편으로, Sonnet이 6편 중 {s1}편에서 {s2}편으로 늘었다", text(proof))

        blocks = re.findall(r"(?s)```(?:text|sh)\n(.*?)\n```", readme)
        guide = (HERE.parent / "results/it57-focus/guide.txt").read_text().strip()
        copied = [text(b) for b in re.findall(r"(?s)<pre[^>]*>(.*?)</pre>", page)]
        self.assertEqual(len(copied), 3)
        self.assertEqual(copied[1], guide)
        for block in (copied[0], copied[2]):
            self.assertIn(block, blocks)
        for name in re.findall(r"url\((fonts/[^)]+)\)", page):
            self.assertTrue((REPO / "docs" / name).is_file(), name)
        # 방문자의 브라우저가 다른 서버에 요청을 보내지 않게 한다.
        self.assertNotRegex(page, r"<(?:script|img|iframe)[^>]+src=|url\(https?:|@import")

    def test_readme_movie_trial(self):
        readme = (REPO / "README.md").read_text()
        first = readme.split("\n### ", 2)[1]
        self.assertIn("](#내-글에-써-보기)", first)
        usage = readme.split("\n## 내 글에 써 보기\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("](examples/insert-many/response.md)", usage)

        # 첫 코드 블록만 복사해도 평가한 지침과 영화 예제의 질문, 자료가 모두 있어야 한다.
        prompt = usage.split("```text\n", 1)[1].split("\n```", 1)[0]
        guide = (HERE.parent / "results/it57-focus/guide.txt").read_text()
        self.assertTrue(prompt.startswith(guide))
        question, facts = prompt[len(guide):].strip().split("\n자료 =\n")
        self.assertRegex(question, r"^독자와 질문 = .+\?")
        lines = (REPO / "examples/insert-many/observed.jsonl").read_text().splitlines()
        info, default, unordered = map(json.loads, lines)
        self.assertIn("MongoDB " + info["server"], facts)
        movies = ", ".join(f"{m['title']}({m['_id']})" for m in info["movies"])
        self.assertIn(movies, facts)
        for result in (default, unordered):
            self.assertIn(str(result["code"]), facts)
            option = str(result["options"].get("ordered", True)).lower()
            self.assertIn(f"ordered: {option}", facts)

    def test_movie_answer_pairs(self):
        folder = HERE.parent / "results/it62-movies"
        data = json.loads((folder / "data.json").read_text())
        guide = (folder.parent / "it57-focus/guide.txt").read_text().rstrip() + "\n\n"
        self.assertEqual(data["guide"], guide)
        first, second = data["questions"]
        self.assertEqual(first.split("\n자료 =\n")[1], second.split("\n자료 =\n")[1])
        self.assertNotEqual(first, second)
        readme = (REPO / "README.md").read_text()
        self.assertIn("```text\n" + guide + first + "\n```", readme)
        answers = {(r["question"], r["alias"], r["arm"]): r for r in data["answers"]}
        self.assertEqual(len(data["answers"]), 8)
        self.assertEqual(len(answers), 8)
        # 첫 두 문단은 실제 오답 전문의 일부다. 편집한 답변과 같은 인용 형식을 쓴다.
        usage = readme.split("\n## 내 글에 써 보기\n", 1)[1].split("\n## ", 1)[0]
        comparison = re.findall(r"(?m)(?:^>[^\n]*\n)+", usage)
        self.assertEqual(len(comparison), 2)
        for block in comparison:
            self.assertRegex(block, r"^> [^\n]+\n>\n> [^\n]+\n$")
        source = answers[1, "haiku", "guide"]["text"].split("\n\n")
        self.assertEqual(comparison[0], "> " + "\n>\n> ".join(source[:2]) + "\n")
        self.assertIn("13번으로 저장되는 영화는 달라질 수 있습니다", comparison[1])
        page = (REPO / "examples/insert-many/compare.md").read_text()
        quotes = re.findall(r"(?m)(?:^>[^\n]*\n)+", page)
        expected = []
        for number, question in enumerate(data["questions"], 1):
            for alias in ("haiku", "sonnet"):
                plain, guided = (answers[number, alias, arm] for arm in ("plain", "guide"))
                self.assertEqual(plain["model"], guided["model"])
                for row, prompt in ((plain, question), (guided, guide + question)):
                    signature = (data["cli"] + data["system"] + prompt).encode()
                    self.assertEqual(row["input"], hashlib.sha256(signature).hexdigest())
                    expected.append(row["text"])
        def contents(text):
            # 휴대전화용으로 표를 나눠도 같은 행과 열에 같은 값이 남아야 한다.
            prose, cells = [], []
            for paragraph in text.split("\n\n"):
                if not paragraph.startswith("|"):
                    prose.append(paragraph)
                    continue
                head, _, *rows = [
                    [value.strip() for value in line.strip("|").split("|")]
                    for line in paragraph.splitlines()
                ]
                for row in rows:
                    self.assertEqual(len(head), len(row))
                    for col, value in zip(head[1:], row[1:]):
                        cells.append((head[0], row[0], col, value))
            return prose, sorted(cells)

        actual = ["\n".join(s[2:] for s in q.splitlines()) for q in quotes]
        self.assertEqual(len(actual), len(expected))
        for source, quote in zip(expected, actual):
            self.assertEqual(contents(source), contents(quote))

    def test_insert_many_guarantees(self):
        folder = REPO / "examples/insert-many"
        program = runpy.run_path(str(folder / "check.py"))
        check, summarize = program["check"], program["summarize"]
        info, default, unordered = map(json.loads, (folder / "observed.jsonl").read_text().splitlines())
        movies = info["movies"]
        observed, possible = check(movies, default, True)
        self.assertEqual(observed, ("저장", "실패", "시도 안 함"))
        self.assertEqual(possible, {observed: [(0, 1, 2)]})
        self.assertEqual(list(summarize(movies, observed, possible)), [
            "이번에 저장한 영화 | Inception", "가능한 저장 편수 | 1편", "모든 경우에 남는 영화 | Inception",
        ])
        observed, possible = check(movies, unordered, False)
        self.assertEqual(observed, ("저장", "실패", "저장"))
        other = ("실패", "저장", "저장")
        self.assertEqual(set(possible), {observed, other})
        self.assertEqual(set(possible[observed]), {(0, 1, 2), (0, 2, 1), (2, 0, 1)})
        self.assertEqual(set(possible[other]), {(1, 0, 2), (1, 2, 0), (2, 1, 0)})
        # 공개 표의 왼쪽 열은 DB 기록, 오른쪽 열은 이 규칙이 허용하는 다른 결과다.
        page = (folder / "README.md").read_text().split("## 같은 입력, 두 가지 결과\n")[1]
        self.assertIn("| 구분 | 이번 기록 | 다른 경우 |", page)
        for key in (13, 14):
            names = [next(m["title"] for m, status in zip(movies, row)
                          if status == "저장" and m["_id"] == key) for row in (observed, other)]
            self.assertIn(f"| `_id` {key} | " + " | ".join(names) + " |", page)
        failed = [movies[row.index("실패")]["title"] for row in (observed, other)]
        self.assertIn("| 실패 | " + " | ".join(failed) + " |", page)
        self.assertIn("| 편수 | 두 편 | 두 편 |", page)
        # 반대 영화가 먼저 저장된 가상 기록도 허용한다. 편수만 맞고 실패 목록이 틀리면 거부한다.
        changed = dict(unordered, stored=movies[1:], failedTitles=["Inception"])
        self.assertEqual(check(movies, changed, False), (other, possible))
        for actual, winner in [(observed, "Inception"), (other, "The Dark Knight")]:
            self.assertEqual(list(summarize(movies, actual, possible)), [
                "이번에 저장한 영화 | " + winner + ", Interstellar",
                "가능한 저장 편수 | 2편", "모든 경우에 남는 영화 | Interstellar",
                "경우에 따라 달라지는 영화 | Inception, The Dark Knight",
                "이번 기록과 맞는 14번 저장 시점 | 오류 전, 오류 후",
            ])
        # 같은 결과라도 먼저 저장한 순서만 남기면 시점 결론도 달라져야 한다.
        first_only = {observed: [(2, 0, 1)], other: possible[other]}
        self.assertEqual(list(summarize(movies, observed, first_only))[-1], "이번 기록과 맞는 14번 저장 시점 | 오류 전")
        for invalid in (dict(changed, failedTitles=["The Dark Knight"]),
                        dict(unordered, options={"ordered": 0}), dict(unordered, code=0),
                        dict(unordered, insertedCount=1), dict(default, options={"ordered": False})):
            with self.assertRaises(ValueError):
                check(movies, invalid, False)
        with self.assertRaises(ValueError):
            check(movies, dict(default, insertedCount=True), True)

    def test_insert_many_example_evidence(self):
        folder = REPO / "examples/insert-many"
        self.assertIn("](examples/insert-many/README.md)", (REPO / "README.md").read_text())
        readme = (folder / "README.md").read_text()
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
        self.assertIn("| 영화 | 기본값(`true`) | `false` |", readme)
        rows = {m["title"]: [m["title"]] for m in movies}
        for result in (default, unordered):
            self.assertEqual(result["code"], 11000)
            self.assertEqual(result["insertedCount"], len(result["stored"]))
            failed = result["failedTitles"]
            self.assertEqual(failed, [m["title"] for m in movies[:2] if m not in result["stored"]])
            statuses = {m["title"]: "저장" for m in result["stored"]}
            statuses.update({title: "실패" for title in failed})
            for title, row in rows.items():
                row.append(statuses.get(title, "시도 안 함"))
        answer = (folder / "response.md").read_text()
        self.assertIn("| 영화 | `true` | `false` |", answer)
        labels = {"저장": "성공", "실패": "실패", "시도 안 함": "시도하지 않음"}
        for movie in movies:
            row = rows[movie["title"]]
            self.assertIn("| " + " | ".join(row) + " |", readme)
            title = f"{movie['title']}({movie['_id']})"
            self.assertIn(f"| {title} | {labels[row[1]]} | {labels[row[2]]} |", answer)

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

    def test_ttl_different_origins(self):
        folder = REPO / "examples/ttl"
        info, *records = map(json.loads, (folder / "compare.jsonl").read_text().splitlines())
        self.assertEqual(info["index"]["key"], {"createdAt": 1})
        self.assertEqual(info["index"]["expireAfterSeconds"], 60)
        docs = {r["doc"]["_id"]: r["doc"] for r in records}
        self.assertEqual(set(docs), {"A", "B"})
        first, second = (
            datetime.strptime(docs[name]["createdAt"], "%Y-%m-%dT%H:%M:%S.%fZ") for name in ("A", "B")
        )
        self.assertEqual(second - first, timedelta(milliseconds=30005))
        page = (folder / "README.md").read_text()
        self.assertIn("30.005초", page)
        self.assertIn("MongoDB " + info["server"], page)
        self.assertEqual(len(records), 6)
        for i, target in enumerate([0, 61000, 100000]):
            cells = []
            for name, record in zip(("A", "B"), records[2*i:2*i+2]):
                self.assertEqual(record["doc"], docs[name])
                self.assertEqual(target, record["targetMs"])
                self.assertLessEqual(target, record["startMs"])
                self.assertLessEqual(record["startMs"], record["endMs"])
                if record["row"] is not None:
                    self.assertEqual(record["row"], record["doc"])
                found = "조회됨" if record["row"] else "조회 안 됨"
                cells.append(f"{record['startMs'] / 1000:.3f}초<br>{found}")
            label = f"{target // 1000}초" if target else "직후"
            self.assertIn("| " + " | ".join([label, *cells]) + " |", page)
        # 이 실행의 결과만 검증한다. 다음 실행에서도 두 결과가 갈려야 하는 것은 아니다.
        self.assertEqual([r["row"] is not None for r in records], [True] * 5 + [False])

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
