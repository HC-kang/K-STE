"""선택 검사. 설치한 Chrome에서 체험과 두 연구의 질문지를 실제로 끝까지 연다."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import effort
import study
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DEMO = (HERE.parents[1] / "docs/try.html").as_uri()
TTL = (HERE.parents[1] / "docs/ttl.html").as_uri()


def fits(page):
    assert page.evaluate("document.body.scrollWidth <= window.innerWidth"), page.url


def ttl(page):
    page.goto(TTL)
    fits(page)
    page.click('[data-mode="before"]')
    assert not page.is_visible("#after") and not page.is_visible("#lab")
    page.click('[data-mode="both"]')
    assert page.is_visible("#lab")
    texts = [" ".join(page.inner_text(f"#{name} .text").split()) for name in ("before", "after")]
    page.check("#skim")
    lengths = {len(text) for text in texts}
    assert int(page.get_attribute("#limit", "max")) == max(lengths)
    for limit in sorted({1, *lengths, *(size - 1 for size in lengths)}):
        page.fill("#limit", str(limit))
        for name, text in zip(("before", "after"), texts):
            if limit < len(text):
                assert page.inner_text(f"#{name} > p") == text[:limit] + "…"
            else:
                assert page.is_visible(f"#{name} .text")
        fits(page)
    assert not page.is_visible("#lab")
    page.click("#reveal")
    assert page.is_visible("#lab")
    page.uncheck("#skim")
    page.click('[data-mode="after"]')
    assert not page.is_visible("#before") and page.is_visible("#after")
    # 쿼리는 61초가 막 지났을 때 한다. 1초에 수정했다면 이미 만료됐다.
    for edit in range(60):
        page.fill("#editAt", str(edit))
        assert page.inner_text("#cosmosCalc") == f"{edit} + 60 = {edit + 60}초"
        assert ("아직 유효" in page.inner_text("#result")) == (edit > 1)
        assert page.locator(".calc").first.inner_text() == "0 + 60 = 60초"
    for edit in (0, 1, 50):
        page.click(f'[data-at="{edit}"]')
        assert page.input_value("#editAt") == str(edit)
    page.click("#timer")
    assert "취소" in page.inner_text("#timer")
    page.click('[data-mode="before"]')
    assert page.inner_text("#timer") == "30초 재기"
    page.click("#jump")
    assert page.is_visible("#guide")
    initial = page.input_value("#guide").splitlines()
    page.click("#never")
    assert page.input_value("#guide").splitlines() == [*initial[:-1], "- 이 알림의 ttl은 -1이다."]
    assert "만료되지 않습니다" in page.inner_text("#criterion")
    page.click("#default")
    assert page.input_value("#guide").splitlines() == initial
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
    page.click("#copy")
    assert "직접 복사" in page.inner_text("#copied")
    fits(page)


def demo(page):
    page.goto(DEMO)
    for i, button in enumerate(page.locator("nav button").all()):
        button.click()
        fits(page)
        assert button.get_attribute("aria-pressed") == "true"
        if i == 0:
            assert "6.4%" in page.inner_text("#answer")
            page.click("#reverse")
            assert "1.6%" in page.inner_text("#answer")
            for count in range(100, 1000, 100):
                page.fill("#quantity", str(count))
                defects = ((1000 - count) * 1 + count * 7) // 100
                assert f"{defects / 10:.1f}%" in page.inner_text("#percent")
                assert ("높아" in page.inner_text("#answer")) == (defects > 26)
                assert page.inner_text("#direct") == f"{count * 7 // 100}개"
                assert page.inner_text("#direct") in page.inner_text("#why")
                assert (
                    page.inner_text("#derive") == f"1,000개 × {count // 10}% × 7% = {count * 7 // 100}개"
                )
            page.click("#mask")
            assert not page.is_visible("#quantity")
            assert not page.is_visible("#lookup")
            assert "알 수 없" in page.inner_text("#answer")
            assert page.locator("#possibilities tbody td:last-child").all_text_contents() == [
                "1.6%",
                "6.4%",
            ]
            fits(page)
            page.click("#mask")
            assert page.input_value("#quantity") == "900"
            assert "6.4%" in page.inner_text("#answer")
        elif i == 1:
            for size, option in enumerate(page.locator("#replicas button").all(), 1):
                option.click()
                assert page.locator(".read.new").count() == max(0, size - 2)
                assert ("언제나" in page.inner_text("#answer")) == (size >= 3)
        elif i == 2:
            assert page.inner_text("#other") == "가능"
            page.click("#logic button:nth-child(2)")
            assert page.inner_text("#other") == "불가능"
        elif i == 3:
            assert "24시간" in page.inner_text("#answer")
            page.click('[data-bounds^="5개"]')
            assert "같습니다" in page.inner_text("#answer")
            page.fill("#revision", "1시간 미만")
            assert "서로 다른 단위" in page.inner_text("#answer")
            page.fill("#original", "어제")
            assert page.get_attribute("#original", "aria-invalid") == "true"
            page.fill("#original", "3600초 이하")
            assert "1시간" in page.inner_text("#answer")
            fits(page)
        elif i == 4:
            for rank, choice in zip((6, 20, 21), page.locator("#ranking button").all(), strict=True):
                choice.click()
                assert page.inner_text("#candidates .target") == str(rank)
                expected = [rank, 1, 2, 3, 4] if rank <= 20 else [1, 2, 3, 4, 5]
                assert page.locator("#finalRanks span").all_text_contents() == [
                    f"{n}위" for n in expected
                ]
                assert ("최종 1위" in page.inner_text("#answer")) == (rank <= 20)
                fits(page)
            page.click("#summary summary")
            assert "T05" in page.inner_text("#edit")
    page.click("#jump")
    page.fill("#audience", "")
    assert page.locator("#copy").is_disabled()
    page.fill("#audience", "고객팀")
    payload = "</textarea><script>throw new Error('injection')</script>"
    page.fill("#source", payload)
    assert page.input_value("#instruction").endswith("고객팀\n자료 = " + payload)
    # 실제 클립보드를 쓰지 않고 성공과 거부를 모두 검사한다.
    page.evaluate(
        "Object.defineProperty(navigator,'clipboard',{value:{writeText: async v=>window.copy=v}})"
    )
    page.click("#copy")
    page.wait_for_function("document.getElementById('copied').innerText==='복사했습니다.'")
    assert page.evaluate("window.copy") == page.input_value("#instruction")
    page.evaluate("() => {navigator.clipboard.writeText=async()=>{throw new Error('denied')}}")
    page.click("#copy")
    page.wait_for_function("document.getElementById('copied').innerText.includes('선택한')")
    fits(page)
    for fragment in ("bounds", "replicas", "logic", "own", "ranking"):
        page.goto(DEMO + "#" + fragment)
        page.wait_for_selector("#" + ("source" if fragment == "own" else fragment))


def crossed(page, folder, form, pairs, tag):
    page.goto((folder / f"{form}.html").as_uri())
    page.click("#go")
    for i, (_, case, _) in enumerate(effort.plan(pairs, form)):
        fits(page)
        assert page.inner_text("#situation") == case["task"]
        if i == 0:
            page.click("#decision button")
            assert page.is_visible("#decision")
        page.check(f"#decision input[value={case['gold']}]")
        if (form, i) in (("A", 2), ("C", 4)):
            if form == "A":
                page.click("#pause")
            else:
                page.evaluate("window.dispatchEvent(new Event('blur'))")
            assert page.is_visible("#stopped")
            page.click("#resume")
            assert page.is_checked(f"#decision input[value={case['gold']}]")
        page.click("#decision button")
        if form == "D" and i == 2:
            page.check("#distraction")
        page.check(f"#check input[value='{'012x'[i % 4]}']")
        page.click("#next")
    page.click("#select")
    code = page.input_value("#code")
    check = effort.parse(code, tag, pairs)
    assert all(row["correct"] for row in check)
    assert [i for i, row in enumerate(check) if row["paused"]] == {"A": [2], "B": [], "C": [4], "D": [2]}[
        form
    ]
    return code


def transfer(page, folder, form):
    page.goto((HERE / "lab.html").as_uri())
    for value in "BAC":
        page.check(f"input[value={value}]")
        page.click("#next")
        assert "맞았습니다" in page.inner_text("#note")
        page.click("#next")
    assert "3문제 중 3문제" in page.inner_text("h1")
    data = study.select(json.loads(study.TRIAL.read_text()), "sonnet", study.DEFAULT)
    path = folder / f"transfer-{form}.html"
    path.write_text(study.survey(data, form, "test"))
    page.goto(path.as_uri())
    page.click("button:visible")
    for sid, _ in study.plan(form):
        for q in study.CASES[sid]["questions"]:
            fits(page)
            page.check(f"input[value={q[3]}]")
            page.click("#next")
    code = page.input_value("textarea")
    assert all(row["perfect"] for row in study.parse(code, "test"))


def main():
    with TemporaryDirectory() as temp, sync_playwright() as playwright:
        chrome = os.environ.get("CHROME_BIN")
        browser = playwright.chromium.launch(
            **({"executable_path": chrome} if chrome else {"channel": "chrome"})
        )
        pairs = effort.validate(json.loads((HERE / "work.json").read_text()))
        folder = Path(temp) / "forms"
        tag = effort.make(folder, pairs)
        codes, problems = [], []
        for width, form in zip([1220, 390, 320, 900], effort.FORMS):
            page = browser.new_page(viewport={"width": width, "height": 800}, offline=True)
            page.set_default_timeout(4000)
            page.on("pageerror", lambda err: problems.append(str(err)))
            page.on(
                "request",
                lambda req: problems.append(req.url) if not req.url.startswith("file:") else None,
            )
            ttl(page)
            demo(page)
            codes.append(crossed(page, folder, form, pairs, tag))
            transfer(page, folder, form)
            assert not problems, problems
            print(width, form, "ok")
            page.close()
        browser.close()
        lines = [" ".join(codes[:2]), " ".join(codes[2:])]
        result = effort.compare(effort.blocks(lines, tag, pairs), pairs)
        assert result["blocks"] == 8 and result["clean"] == result["right"] == 5, result


if __name__ == "__main__":
    main()
