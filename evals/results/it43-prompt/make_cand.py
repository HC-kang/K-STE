"""43차 후보. R: K1에 규칙 한 줄. E: K1 예시 칸에 전후 예시 한 쌍. RE: 둘 다.
자리를 위해 세 팔 모두 K13의 둘째 예시(번역 30쪽)와 K10 예시를 지운다.
사용법: python3 make_cand.py <사본 루트> base|R|E|RE (base는 자리 줄이기만 한다)
"""
import pathlib, sys
root, arm = pathlib.Path(sys.argv[1]), sys.argv[2]
ANCH = " 문서는 제목 다음 첫 문단에 요지를 쓴다."
RULE = " 질문이 여러 항목을 물으면 그 항목을 라벨로 삼아 순서대로 답한다. 어느 경우인지 물으면 그 답을 먼저 쓴다."
EX_OLD = '| "어제 23시 배포 이후 검색 페이지 오류는 다시 나지 않았습니다." |'
EX_NEW = '| "어제 23시 배포 이후 검색 페이지 오류는 다시 나지 않았습니다." "원인이 뭐고 언제 고쳐져?"에는 "**원인**", "**복구 예정**" 라벨로 답한다. |'
TRIM = ' 사실이 "번역 30쪽 검수, 오류 2건 수정"이면 "번역 검수를 마쳤습니다" 대신 "번역 30쪽을 검수했고 오류 2건을 고쳤습니다"라고 쓴다.'
TRIM2 = ' "**원인**" 아래에 "- 아직 모릅니다."를 쓴다. |'
EDITS = [(TRIM, ""), (TRIM2, " |")]
if arm == "base": pass
if "R" in arm: EDITS.append((ANCH, RULE + ANCH))
if "E" in arm: EDITS.append((EX_OLD, EX_NEW))
f = root / "skills/k-ste/SKILL.md"; t = f.read_text(encoding="utf-8")
for old, new in EDITS:
    assert t.count(old) == 1, old[:30]
    t = t.replace(old, new)
f.write_text(t, encoding="utf-8")
body = t.split("---", 2)[2]
print(arm, "SKILL body", len(body)); assert len(body) <= 6478
