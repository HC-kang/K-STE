"""35차 후보: K1에 공지의 요지 먼저(할 일, 기한, 대상)를 더한다. 근거는 X16(evals/reader/exp/X16-gaejo).
사용법: python3 evals/results/it35-prompt/make_cand.py <사본 루트>
짧은판은 1,500자 한도라서 바꾸지 않는다.
"""
import pathlib, re, sys
root = pathlib.Path(sys.argv[1])
OLD = '문서는 제목 다음 첫 문단에 요지를 쓴다.'
NEW = OLD + ' 공지, 안내, 요청 글은 첫 문단에 독자가 할 일, 기한, 대상을 먼저 쓰고, 목적과 배경은 그 뒤에 쓴다.'
# SKILL.md 본문은 6,478자 한도라서 짧게 쓰고, K1 예시를 줄여 자리를 만든다.
EDITS = {
    "prompts/system-prompt.md": [(OLD, NEW)],
    "skills/k-ste/SKILL.md": [(OLD, '문서와 공지는 첫 문단에 요지(공지는 할 일, 기한, 대상)를 쓴다.'),
                              ('"어제 23시 배포 이후 검색 페이지 오류는 다시 나지 않았습니다."', '"23시 배포 이후 검색 오류는 다시 나지 않았습니다."')],
}
for rel, pairs in EDITS.items():
    f = root / rel; t = f.read_text(encoding="utf-8")
    for old, new in pairs:
        n = t.count(old); assert n == 1, (rel, old[:30], n)
        t = t.replace(old, new)
    f.write_text(t, encoding="utf-8")
p = (root / "prompts/system-prompt.md").read_text(encoding="utf-8")
full = re.search(r"<!-- full:start -->\n(.*?)<!-- full:end -->", p, re.S).group(1).strip()
body = (root / "skills/k-ste/SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
print(f"full {len(full)}, SKILL body {len(body)}")
