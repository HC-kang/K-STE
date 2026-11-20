"""38차 후보: 스킬 설명(description)에 새 글 종류와 한국어 요청 표현을 더한다.
근거: haiku는 새 글 요청에서 스킬을 적게 부른다(30-37차 trace: S10 9/41, S19 5/23, S18 11/26, S24 7/20). 고치는 요청(S5-S7)은 거의 다 부른다. 지금 설명의 한국어 표현은 고치는 요청뿐이다.
설명은 본문 한도(6,478자)에 들지 않는다. 사용법: python3 evals/results/it38-prompt/make_cand.py <사본 루트>
"""
import pathlib, re, sys
f = pathlib.Path(sys.argv[1]) / "skills/k-ste/SKILL.md"
t = f.read_text(encoding="utf-8")
OLD = re.search(r"^description: .*$", t, re.M).group(0)
NEW = ('description: Use for any Korean work text a colleague will read or act on, both when writing new text and when rewriting. '
       'New text includes answers, Slack messages, announcements and notices (공지, 안내), emails (메일), status updates, incident reports, '
       'analysis write-ups, PR descriptions, commit messages, runbooks, policies, meeting notes, error messages, and prompts for another agent. '
       'Korean requests look like "써줘", "작성해줘", "정리해줘", "공지 써줘", "메일 써줘", "쉽게 바꿔줘", "다듬어줘", "고쳐줘", "줄여줘", "짧게", '
       '"읽기 쉽게", "검사해줘", "문제를 찾아줘", "어디가 문제야", "번역투", "AI 말투", "K-STE", "STE". Not for marketing copy or creative writing.')
t = t.replace(OLD, NEW, 1); f.write_text(t, encoding="utf-8")
print(len(OLD), "->", len(NEW)); assert len(NEW) <= 1024
