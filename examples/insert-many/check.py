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
    if record["options"] != ({} if ordered else {"ordered": False}) or record["code"] != 11000:
        raise ValueError("실행 설정이나 오류 코드가 예제와 다르다.")
    results = outcomes(movies, ordered)
    for status in results:
        saved = [m for m, s in zip(movies, status) if s == "저장"]
        failed = [m["title"] for m, s in zip(movies, status) if s == "실패"]
        if (record["stored"], record["insertedCount"], record["failedTitles"]) == (saved, len(saved), failed):
            return status, results
    raise ValueError("저장 목록, 건수, 실패 목록을 예제의 규칙으로 설명할 수 없다.")


def main(path):
    info, default, unordered = map(json.loads, path.read_text().splitlines())
    movies = info["movies"]
    if [m["_id"] for m in movies] != [13, 13, 14] or len({m["title"] for m in movies}) != 3:
        raise ValueError("서로 다른 영화 세 편에 13, 13, 14를 부여한 예제만 검사한다.")
    print("영화별 결과 | " + " | ".join(m["title"] for m in movies))
    for ordered, record in [(True, default), (False, unordered)]:
        actual, results = check(movies, record, ordered)
        print("ordered:", str(ordered).lower())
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
    main(parser.parse_args().path)
