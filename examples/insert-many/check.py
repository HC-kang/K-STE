"""영화 세 편의 실행 기록을 순서와 중복 키 규칙으로 설명할 수 있는지 검사한다."""

import argparse
import json
from itertools import permutations
from pathlib import Path


def outcomes(movies, ordered):
    """영화별 저장, 실패, 미시도 결과가 같은 순서를 한데 묶는다."""
    indices = tuple(range(len(movies)))
    orders = [indices] if ordered else permutations(indices)
    results = {}
    for order in orders:
        seen = set()
        status = ["시도 안 함"] * len(movies)
        for i in order:
            key = movies[i]["_id"]
            if key in seen:
                status[i] = "실패"
                if ordered:
                    break
            else:
                seen.add(key)
                status[i] = "저장"
        results.setdefault(tuple(status), []).append(order)
    return results


def check(movies, record, ordered):
    options = record["options"]
    if options != ({} if ordered else {"ordered": False}) or options.get("ordered", True) is not ordered:
        raise ValueError("실행 설정이 예제와 다르다.")
    if record["code"] != 11000 or type(record["insertedCount"]) is not int:
        raise ValueError("오류 코드가 11000이 아니거나 저장 건수가 정수가 아니다.")
    results = outcomes(movies, ordered)
    for status in results:
        saved = [m for m, s in zip(movies, status) if s == "저장"]
        failed = [m["title"] for m, s in zip(movies, status) if s == "실패"]
        if (record["stored"], record["insertedCount"], record["failedTitles"]) == (saved, len(saved), failed):
            return status, results
    raise ValueError("저장 목록, 건수, 실패 목록을 예제의 규칙으로 설명할 수 없다.")


def summarize(movies, actual, results):
    """같은 입력의 모든 결과와 이번 기록에 맞는 순서를 따로 비교한다."""
    def titles(indices):
        return ", ".join(movies[i]["title"] for i in sorted(indices))

    saved = [{i for i, value in enumerate(row) if value == "저장"} for row in results]
    common = set.intersection(*saved)
    variable = set.union(*saved) - common
    counts = {len(group) for group in saved}
    yield "이번에 저장한 영화 | " + titles(i for i, value in enumerate(actual) if value == "저장")
    yield "가능한 저장 편수 | " + ", ".join(f"{n}편" for n in sorted(counts))
    yield "모든 경우에 남는 영화 | " + titles(common)
    if variable:
        yield "경우에 따라 달라지는 영화 | " + titles(variable)
    if actual[2] == "저장":
        failed = actual.index("실패")
        before = {order.index(2) < order.index(failed) for order in results[actual]}
        times = [label for test, label in [(True, "오류 전"), (False, "오류 후")] if test in before]
        yield "이번 기록과 맞는 14번 저장 시점 | " + ", ".join(times)


def main(path):
    info, default, unordered = map(json.loads, path.read_text().splitlines())
    movies = info["movies"]
    if ([m["_id"] for m in movies] != [13, 13, 14]
            or not all(isinstance(m["title"], str) and m["title"].strip() for m in movies)
            or len({m["title"] for m in movies}) != 3):
        raise ValueError("서로 다른 영화 세 편에 13, 13, 14를 부여한 예제만 검사한다.")
    runs = [(True, check(movies, default, True)), (False, check(movies, unordered, False))]
    print("빈 컬렉션에 이 세 편만 넣고 중복 키 외에 다른 오류가 없다고 가정한다.")
    for ordered, (actual, results) in runs:
        print("\nordered:", str(ordered).lower())
        for line in summarize(movies, actual, results):
            print(line)
        print("영화별 결과 | " + " | ".join(m["title"] for m in movies))
        for status, orders in results.items():
            label = "기록과 일치" if status == actual else "다른 경우"
            print(" | ".join((label, *status)))
            for order in orders:
                attempts = (
                    movies[i]["title"] + ("(오류)" if status[i] == "실패" else "")
                    for i in order if status[i] != "시도 안 함"
                )
                print("  규칙상 가능한 시도 순서:", " → ".join(attempts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=Path(__file__).with_name("observed.jsonl"))
    try:
        main(parser.parse_args().path)
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(f"예제의 세 줄짜리 실행 기록을 확인하십시오. {error}")
