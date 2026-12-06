"""53차 후보: 설치본(로컬 main 464d57b0)에만 있던 규칙 두 문장과 description을 레포로 올린다.
사용법: python3 evals/results/it53-upstream/make_cand.py <사본 루트>
짧은판은 1,500자 한도라서 바꾸지 않는다. SKILL.md 본문은 6,478자 한도라서 같은 뜻이 남는 곳 세 곳을 줄인다.
"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1])
DEC = "결정을 묻는 답은 첫 문단에 결론과 그 결론을 가른 사실이나 조건을 쓰고, 세부 근거는 뒤에 쓴다."
TAB = "표 칸에는 짧은 값만 두고 설명은 표 아래 목록으로 쓴다."
K1 = "질문 되풀이로 시작하지 않는다."
CMP = "같은 기준의 비교는 표로 쓴다."
OLD_DESC = ('description: Use when writing or rewriting Korean text that a colleague will read or act on, such as answers, '
            'Slack messages, status updates, incident reports, PR descriptions, commit messages, runbooks, meeting notes, '
            'error messages, or prompts for another agent. Also use when the user asks to make Korean text easier to read or '
            'to check it, for example "쉽게 바꿔줘"')
NEW_DESC = ('description: Use for any Korean work text a colleague will read or act on, both when writing new text and when '
            'rewriting. New text includes answers, Slack messages, announcements and notices (공지, 안내), emails (메일), '
            'status updates, incident reports, analysis write-ups, PR descriptions, commit messages, runbooks, policies, '
            'meeting notes, error messages, and prompts for another agent. Korean requests look like "써줘", "작성해줘", '
            '"정리해줘", "공지 써줘", "메일 써줘", "쉽게 바꿔줘"')
EDITS = {
    "skills/k-ste/SKILL.md": [
        (OLD_DESC, NEW_DESC),
        (K1, f"{K1} {DEC}"),
        (CMP, f"{CMP} {TAB}"),
        # 줄임 1: 점검 2번에 `:emoji:`가 있다.
        ("이모지 코드(`:emoji:`)", "이모지 코드"),
        # 줄임 2: 출력의 모양(재작성: "원문의 문체를 유지한다.")과 점검 6번("재작성은 원문의 문체다.")에 같은 말이 있다.
        (" 재작성은 원문의 문체를 유지한다. |", " |"),
        # 줄임 3: 규칙이 아닌 출처 소개다. README 첫 문단에 같은 내용이 있다.
        (" 이 규칙은 ASD-STE100(항공 정비 문서용 통제 언어)의 원칙을 한국어 업무 글에 맞게 옮긴 것이다.", ""),
    ],
    "prompts/system-prompt.md": [(K1, f"{K1} {DEC}"), (CMP, f"{CMP} {TAB}")],
}
for rel, pairs in EDITS.items():
    f = root / rel
    t = f.read_text(encoding="utf-8")
    for old, new in pairs:
        n = t.count(old)
        if rel == "prompts/system-prompt.md":  # 전체판 블록에만 바꾼다
            full = re.search(r"<!-- full:start -->\n.*?<!-- full:end -->", t, re.S).group(0)
            assert full.count(old) == 1, (rel, old[:30], full.count(old))
            t = t.replace(full, full.replace(old, new))
        else:
            assert n == 1, (rel, old[:30], n)
            t = t.replace(old, new)
    f.write_text(t, encoding="utf-8")
p = (root / "prompts/system-prompt.md").read_text(encoding="utf-8")
blk = lambda k: re.search(rf"<!-- {k}:start -->\n(.*?)<!-- {k}:end -->", p, re.S).group(1).strip()
s = (root / "skills/k-ste/SKILL.md").read_text(encoding="utf-8")
body = s.split("---", 2)[2]
desc = re.search(r"^description: (.*)$", s, re.M).group(1)
print(f"short {len(blk('short'))}, full {len(blk('full'))}, SKILL body {len(body)}, description {len(desc)}")
assert len(body) <= 6478 and len(blk("short")) <= 1500 and len(desc) <= 1024
