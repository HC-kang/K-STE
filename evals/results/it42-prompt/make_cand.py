"""42차 후보 C: 답변 순서 1단계를 "독자가 다시 말할 한 문장"을 먼저 정하는 절차로 바꾼다. 실제 사례에서 사용자가 직접 만든 문장이 이것이었다.
자리를 위해 "글을 짧게 만드는 것은 목표가 아니다."를 지운다(두 외부 리뷰가 사용자의 간결성 목표와 어긋난다고 지적).
사용법: python3 make_cand.py <사본 루트>
"""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
EDITS = [("1. 첫 문장: 답, 결과, 현재 상태 중 하나.",
          "1. 첫 문장: 독자가 이 답을 한 문장으로 다시 말할 문장. 답, 결과, 현재 상태 중 하나다."),
         (" 글을 짧게 만드는 것은 목표가 아니다.", "")]
f = root / "skills/k-ste/SKILL.md"; t = f.read_text(encoding="utf-8")
for old, new in EDITS:
    assert t.count(old) == 1, old[:30]
    t = t.replace(old, new)
f.write_text(t, encoding="utf-8")
body = t.split("---", 2)[2]
print("SKILL body", len(body)); assert len(body) <= 6478
