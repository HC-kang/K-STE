"""41차 후보. A: 40차 문장(대상의 성격). B: Astra와 Fable이 함께 낸 일반 문장(결론과 그것을 가른 사실이나 조건).
사용법: python3 make_cand.py <사본 루트> <A|B>. 본문 한도 6,478자를 지키려고 36차와 같은 세 곳을 줄인다.
"""
import pathlib, sys
root, arm = pathlib.Path(sys.argv[1]), sys.argv[2]
RULE = {"A": "결정을 묻는 답은 첫 문단에 대상의 성격(원본인가 사본인가)과 결론을 쓰고, 식별자는 근거로 뒤에 쓴다.",
        "B": "결정을 묻는 답은 첫 문단에 결론과 그 결론을 가른 사실이나 조건을 쓰고, 세부 근거는 뒤에 쓴다."}[arm]
OLD = '문서는 제목 다음 첫 문단에 요지를 쓴다.'
EDITS = [(OLD, RULE + ' ' + OLD), (' "~한다"는 사실 서술로도 읽힌다.', ''), ('이모지 코드(`:emoji:`)', '이모지 코드'),
         (' "서비스가 멈췄습니다"는 그대로 둔다.', '')]
f = root / "skills/k-ste/SKILL.md"; t = f.read_text(encoding="utf-8")
for old, new in EDITS:
    assert t.count(old) == 1, old[:30]
    t = t.replace(old, new)
f.write_text(t, encoding="utf-8")
body = t.split("---", 2)[2]
print(arm, "SKILL body", len(body)); assert len(body) <= 6478
