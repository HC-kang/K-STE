"""53차 표 지표. S55, S56 출력의 표 칸 길이와 핵심 사실 누락을 센다.
사용법: python3 tables.py <출력 .md> ...  (인자 없이 실행하면 자체 시험)
- 칸 길이: 머리 줄과 구분 줄을 뺀 표 칸의 글자 수(앞뒤 빈칸, `**` 제외)다. 51차(로컬 main)의 평균 칸 길이와 같은 뜻이다.
- 누락: 출력 어디에도 없는 핵심 사실 수다. 표 밖 목록에 있어도 있는 것으로 센다(T 규칙의 약점은 사실을 표 밖으로 옮기는 것이지 지우는 것이 아니다).
"""
import re, sys

FACTS = {
    "S55": ["7\\.2\\.6", "OPS-310", "OPS-313", "OPS-320", "OPS-342", "2\\.440", "방화벽", "3\\.0\\.15", "OPS-330"],
    "S56": ["14일", "감사 로그", "1년", "12월 1일|12/1|12-01", "긴급", "팀장.{0,3}승인", "다음 ?주", "1주", "김도윤", "위키"],
}


def cells(text):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")) or re.fullmatch(r"\|[\s:|-]+\|", s):
            continue
        out.append([c.strip().replace("**", "") for c in s[1:-1].split("|")])
    return [c for row in out[1:] for c in row]  # 첫 줄은 머리 줄이다


def score(text, sid):
    cs = cells(text)
    miss = [f for f in FACTS[sid] if not re.search(f, text)]
    return {"n_cells": len(cs), "sum_len": sum(map(len, cs)), "max_len": max(map(len, cs), default=0),
            "long": sum(len(c) > 30 for c in cs), "missing": len(miss), "missing_list": miss}


def self_test():
    t = "| 대상 | 일감 | 상태 |\n|---|---|---|\n| Redis | OPS-310 | 진행 중 |\n| **Jenkins** | OPS-342 | 2.440 유지, 방화벽으로 외부 접근을 막고 GitHub Actions로 옮기는 중 |\n"
    r = score(t, "S55")
    assert r["n_cells"] == 6 and r["max_len"] == len("2.440 유지, 방화벽으로 외부 접근을 막고 GitHub Actions로 옮기는 중"), r
    assert r["long"] == 1 and r["missing"] == 5, r  # 7.2.6, OPS-313, OPS-320, 3.0.15, OPS-330
    r = score("표 없음. 감사 로그는 1년, 12/1 적용, 14일, 긴급 패치는 팀장 승인, 다음주, 1주, 김도윤, 위키", "S56")
    assert r["n_cells"] == 0 and r["missing"] == 0, r
    print("self-test ok")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_test()
    for p in sys.argv[1:]:
        print(p, score(open(p, encoding="utf-8").read(), p.rsplit("/", 1)[-1][:-3]))
