"""40차 후보: SKILL.md K1에 판단 답변 규칙(대상의 성격 분류 → 결론 → 근거)을 넣는다. 실제 사례(11-17, 개인정보 로그 컬렉션)에서 나왔다.
사용법: python3 make_cand.py <사본 루트>. 본문 한도 6,478자를 지키려고 36차와 같은 세 곳을 줄인다.
"""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
OLD = '문서는 제목 다음 첫 문단에 요지를 쓴다.'
EDITS = [
    (OLD, '결정을 묻는 답은 첫 문단에 대상의 성격(원본인가 사본인가)과 결론을 쓰고, 식별자는 근거로 뒤에 쓴다. ' + OLD),
    (' "~한다"는 사실 서술로도 읽힌다.', ''),
    ('이모지 코드(`:emoji:`)', '이모지 코드'),
    (' "서비스가 멈췄습니다"는 그대로 둔다.', ''),
]
f = root / "skills/k-ste/SKILL.md"; t = f.read_text(encoding="utf-8")
for old, new in EDITS:
    assert t.count(old) == 1, old[:30]
    t = t.replace(old, new)
f.write_text(t, encoding="utf-8")
body = t.split("---", 2)[2]
print("SKILL body", len(body)); assert len(body) <= 6478
