"""46차 후보. 45차 예비에서 재현된 실패 두 가지를 겨냥한다.
A: K8에 "비개발자 독자에게는 코드 식별자 대신 하는 일을 쓴다".
B: A + K1에 "바뀐 것이나 장애를 설명하는 답은 영향이 없는 곳도 쓴다".
자리를 위해 두 팔 모두 K13 둘째 예시와 K10 예시를 지운다(43차 base와 같은 줄이기).
사용법: python3 make_cand.py <사본 루트> A|B
"""
import pathlib, sys
root, arm = pathlib.Path(sys.argv[1]), sys.argv[2]
TRIM = ' 사실이 "번역 30쪽 검수, 오류 2건 수정"이면 "번역 검수를 마쳤습니다" 대신 "번역 30쪽을 검수했고 오류 2건을 고쳤습니다"라고 쓴다.'
TRIM2 = ' "**원인**" 아래에 "- 아직 모릅니다."를 쓴다. |'
K8 = " 재작성에서는 이 조건이 없으면 풀이를 더하지 않는다."
K8N = " 비개발자 독자에게는 함수, 칸, 큐 같은 코드 식별자 대신 그것이 하는 일을 쓴다." + K8
K1 = " 문서는 제목 다음 첫 문단에 요지를 쓴다."
K1N = " 바뀐 것이나 장애를 설명하는 답은 영향이 없는 곳도 쓴다." + K1
E = [(TRIM, ""), (TRIM2, " |"), (K8, K8N)] + ([(K1, K1N)] if arm == "B" else [])
f = root / "skills/k-ste/SKILL.md"; t = f.read_text(encoding="utf-8")
for a, b in E:
    assert t.count(a) == 1, a[:30]; t = t.replace(a, b)
f.write_text(t, encoding="utf-8")
n = len(t.split("---", 2)[2]); print(arm, "SKILL body", n); assert n <= 6478
