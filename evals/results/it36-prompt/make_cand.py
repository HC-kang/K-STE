"""36차 후보: SKILL.md K1에 35차 전체판과 같은 뜻의 공지 규칙을 넣는다. 35차 스킬판은 줄인 문장("요지(공지는 할 일, 기한, 대상)")이라 G1 26/50에 그쳤다.
사용법: python3 evals/results/it36-prompt/make_cand.py <사본 루트>
본문 한도 6,478자를 지키려고 K1 예를 공지 예로 바꾸고, K12의 근거 문장, K10의 `:emoji:` 예, K5 예의 둘째 문장(규칙 문장과 같은 뜻)을 지운다. 전체판과 짧은판은 바꾸지 않는다.
"""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
OLD = '문서는 제목 다음 첫 문단에 요지를 쓴다.'
EDITS = [
    (OLD, OLD + ' 공지, 안내, 요청 글은 첫 문단에 독자가 할 일, 기한, 대상을 먼저 쓰고, 배경은 뒤에 쓴다.'),
    ('"어제 23시 배포 이후 검색 페이지 오류는 다시 나지 않았습니다."', '"전 직원은 12월 2일까지 노트북을 반납해 주세요."'),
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
