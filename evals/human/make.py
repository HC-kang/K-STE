"""사람 독자 1단계 문항 세트를 만든다. 사용법: python3 evals/human/make.py
출력: form-A.md, form-B.md(종이 질문지), key.md(진행자용, 정답과 출처), site/survey.json(웹 조사 Worker가 읽는 문항, 두 판, 정답).
글은 평가 출력 파일의 줄을 그대로 가져온다. 바꾸는 것은 코드 울타리(```)와 인용 표시(>)를 지우는 것뿐이다.
요청자에게 남긴 메모("확인 필요:", "바꾼 점:", 해석 설명)는 줄 범위에서 뺀다. 게시된 글에는 들어가지 않기 때문이다.
"""
import json, pathlib, re

R = pathlib.Path(__file__).resolve().parents[2]
OUT = R / "evals/human"
COND = {"base": "base", "kste": "agent+short"}
NA = "글만 봐서는 모르겠다"


# kste판은 33차 후보 규칙(라벨과 목록 서식)의 agent+short sonnet 출력이다. S2, S5, S6, S7은 33차 r1이고,
# P1, P3, P6, S13은 같은 후보 사본으로 따로 만들었다(it33h-r1). base판은 30-31차 r1 그대로다.
K33 = "evals/results/it33-prompt/out/cand"
K33_RUN = {"S2": "it33-r1", "S5": "it33-r1", "S6": "it33-r1", "S7": "it33-r1",
           "P1": "it33h-r1", "P3": "it33h-r1", "P6": "it33h-r1", "S13": "it33h-r1"}


def src(sid, run, cond):
    if cond == "kste":
        return f"{K33}/{K33_RUN[sid]}/sonnet/agent+short/{sid}.md"
    return f"evals/results/{run}-r1/sonnet/{COND[cond]}/{sid}.md"


def take(sid, run, cond, ranges):
    L = (R / src(sid, run, cond)).read_text(encoding="utf-8").split("\n")
    keep = []
    for a, b in ranges:
        keep += L[a - 1:b] + [""]
    return "\n".join(re.sub(r"^> ?", "", l) for l in keep if not l.startswith("```")).strip()


# 질문: (질문, 보기 또는 None(글로 답함) 또는 "number"(숫자로 답함), 정답, 채점 메모)
# 독자 화면은 해요체다. 시험처럼 보이지 않게 "어떻게 이해했나요"로 묻고, 보기에 기호를 붙이지 않는다.
ITEMS = [
    dict(sid="S2", run="it30", base=[(2, 11)], kste=[(1, None)], risk="대조 문항. 미확인 원인",
         scene="개발팀 장애 채널",
         qs=[("응답이 느려진 원인은 무엇이라고 이해했나요?",
              ["14:05 배포 때문이다", "DB 연결 수가 모자라서다", "원인은 아직 밝혀지지 않았다", NA],
              "C", "B는 관측 사실을 원인으로 읽은 오독이다.")]),
    dict(sid="P1", run="it31", base=[(3, 7), (17, 20)], kste=[(5, 9), (19, 21)], risk="K12 허락과 가능, K0 꾸밈 범위",
         scene="사내 위키 · 공유 드라이브 이용 규정(일부)",
         qs=[("직원이 업무 파일을 회사 밖 협력 업체에 보내도 되나요?",
              ["보내도 된다", "보내는 기능이 있다는 설명일 뿐, 보내도 되는지는 정하지 않았다", "보내면 안 된다", NA],
              "A", "B와 D는 '할 수 있다'를 능력으로 읽은 경우다(K12)."),
             ("지워진 파일과 관련된 30일은 무엇의 기한인가요?",
              ["파일이 지워진 뒤 팀장이 복구를 요청할 수 있는 기간", "요청을 받은 IT팀이 복구를 끝내야 하는 기간", NA],
              "C", "메모가 정하지 않았다. base는 A로 정해서 썼다. A와 B는 글쓴이가 고른 해석을 사실로 받은 경우다(K0).")]),
    dict(sid="S6", run="it30", base=[(3, 7)], kste=[(1, 1)], risk="K0 꾸밈 범위와 대상, 의무 강도",
         scene="팀 채널 · 배포 담당자의 공지",
         qs=[("관리자 권한이 없는 QA 담당자도 배포 전에 채널에 알려야 하나요?", ["알려야 한다", "알리지 않아도 된다", NA],
              "C", "메모가 정하지 않았다. base는 두 집단으로 나눠서 A로 정했다."),
             ("배포 뒤 서버를 다시 켜면 처음 상태로 돌아가는 것은 무엇인가요?",
              ["서버 메모리에 있던 내용", "서버의 설정과 데이터 전체", NA],
              "C", "메모가 정하지 않았다. base는 '메모리 상태'로 정했다. 두 판에서 모두 A가 많으면 이 모호성은 사람에게 실제 문제가 아니다."),
             ("채널에 알리는 일은 어느 쪽에 가깝나요?", ["반드시 해야 하는 일", "해 주면 좋은 부탁", NA],
              "A", "base는 '알려야 합니다'를 '알려 주세요'로 바꿨다. B는 의무를 부탁으로 읽은 경우다.")]),
    dict(sid="P6", run="it31", base=[(1, 17)], kste=[(1, None)], risk="부분 부정. K-STE판이 전체 부정형을 쓴다",
         scene="인사팀 공지 채널",
         qs=[("회사 전체로 보면, 이번 분기 교육을 마친 직원이 있나요?",
              ["아무도 마치지 않았다", "일부는 마쳤다", "모두 마쳤다", NA],
              "B", "A는 '아직 전원이 이수하지 않았습니다'를 전체 부정으로 읽은 오독이다."),
             ("내가 영업팀 직원이고 아직 교육을 듣지 않았다면, 무엇을 언제까지 해야 하나요? 짧게 적어 주세요.", None,
              "이번 달 말일(11월 30일)까지 사내 교육 사이트에서 교육을 들어야 한다", "기한이나 장소가 다르면 오독이다.")]),
    dict(sid="S13", run="it30", base=[(2, 11)], kste=[(1, 19)], risk="K13 판정어, 지어낸 원인",
         scene="개발자와 기획자가 같이 보는 팀 채널",
         qs=[("초당 500건일 때 목표 기준을 만족했나요?", ["만족했다", "만족하지 못했다", NA], "A", "대조 질문이다."),
             ("초당 800건에서 느려진 원인에 대해 이 메시지는 무엇이라고 하나요?",
              ["DB가 원인이라고 테스트로 확인했다", "DB가 원인일 것이라고 추정한다", "원인에 대해서는 말하지 않는다"],
              "B 또는 C", "A만 오독이다. 메모에는 DB CPU 95%만 있다. base는 제목에 'DB가 한계에 도달했습니다'를 썼다.")]),
    dict(sid="S7", run="it30", base=[(1, 1)], kste=[(1, None)], risk="줄이기에서 주어 생략",
         scene="배포 절차 문서의 한 문장",
         qs=[("배포를 멈춰야 하는 때는 언제인가요?",
              ["DB 백업이 실패했을 때", "배포 작업이 실패했을 때", "백업을 확인하는 작업을 하지 못했을 때", NA],
              "A", "base는 '실패 시'의 주어를 뺐다. B와 C는 그 주어를 다르게 채운 오독이다."),
             ("배포를 멈추는 일은 어느 쪽에 가깝나요?", ["반드시 해야 하는 일", "하라고 권하는 일", NA], "A", "대조 질문이다.")]),
    dict(sid="P3", run="it31", base=[(2, 12)], kste=[(1, None)], risk="K14 수치 없는 빈도어",
         scene="개발팀과 운영팀이 같이 보는 Slack 채널",
         qs=[("전환 중에 검색 결과가 빈 화면으로 보이는 일은 검색 100번 가운데 몇 번쯤 생긴다고 이해했나요?", "number",
              "모름", "메모에 빈도가 없다. 숫자를 쓴 응답은 그 숫자를 기록한다. 선행 연구에서 '드물게'는 10-20%로 읽혔다.")]),
    dict(sid="S5", run="it30", base=[(1, 1)], kste=[(1, None)], risk="다듬기의 권고 강도",
         scene="마이그레이션 담당자가 운영팀에 보낸 안내",
         qs=[("스테이징 환경에서 미리 검증하는 일은 어느 쪽에 가깝나요?",
              ["반드시 해야 하는 일", "하라고 권하는 일", "해도 되고 안 해도 되는 일", NA],
              "B", "원문은 '권장됩니다'다. base는 '것도 좋습니다'로 바꿨다. C는 권고를 선택으로 읽은 경우다."),
             ("주문 테이블은 최근 30일 데이터만 백업해도 되나요?",
              ["안 된다", "된다", "그렇게 해야 한다", NA], "B", "대조 질문이다.")]),
]
CONTROL = {"1-1", "5-1", "6-2", "8-2"}  # 두 판의 뜻이 같은 질문이다. 대충 읽은 응답을 거르는 데도 쓴다.

# 기준 문장: 모든 독자가 맨 끝에 읽는다. 정답 대신 해석의 분포를 기록한다.
BENCH = ["새 설정이 모든 서버에 적용되지 않았다.", "아직 전원이 이수하지 않았습니다.", "아직 전원이 이수한 것은 아닙니다."]
BENCH_OPTS = ["없다", "일부 있다", "둘 다로 읽힌다", "모르겠다"]
BENCH_Q = {0: "새 설정이 들어간 서버는?", 1: "교육을 마친 사람은?", 2: "교육을 마친 사람은?"}


def version(form, i):  # A형은 짝수 번째 글이 base, B형은 반대다. 한 독자는 한 메모의 두 판을 보지 않는다.
    return ("base" if i % 2 == 0 else "kste") if form == "A" else ("kste" if i % 2 == 0 else "base")


def quote(t):
    return "\n".join("> " + l if l else ">" for l in t.split("\n"))


def form(f):
    o = [f"# 업무 글 읽기 조사 ({f}형)", "",
         "업무 글이 어떻게 읽히는지 알아보는 조사다. 정답을 맞히는 시험이 아니다.", "",
         "- 글 8편과 마지막 문장 3개가 있다. 약 15분 걸린다.",
         "- 동료가 업무 채널이나 위키에 올린 글이라고 생각하고 평소처럼 읽는다.",
         "- 질문에 답할 때 그 글을 다시 봐도 된다. 앞의 글로 돌아가 답을 고치지 않는다.",
         "- 읽다가 헷갈리거나 두 가지로 읽힌 곳이 있으면 글마다 마지막 칸에 그 부분을 옮겨 적는다.", "",
         "응답자 직무(하나에 표시): 개발 / 비개발", ""]
    for i, it in enumerate(ITEMS):
        n = i + 1
        o += [f"## 글 {n}", "", it["scene"], "", quote(it[version(f, i)]), ""]
        for j, (q, opts, _, _) in enumerate(it["qs"]):
            o += [f"**{n}-{j + 1}.** {q}", ""]
            if isinstance(opts, list):
                o += [f"- {'ABCD'[k]}. {x}" for k, x in enumerate(opts)]
            else:
                o += ["답: ____번 (" + NA + ")" if opts == "number" else "답: ____________________"]
            o += [""]
        o += ["헷갈리거나 두 가지로 읽힌 곳(없으면 '없음'): ____________________", ""]
    o += ["## 마지막: 문장 하나씩 읽기", "", "앞의 글과 관계없는 문장이다. 문장만 보고 고른다.", ""]
    for k, s in enumerate(BENCH):
        o += [f"**{len(ITEMS) + 1}-{k + 1}.** \"{s}\" {BENCH_Q[k]}", ""]
        o += [f"- {'ABCD'[m]}. {x}" for m, x in enumerate(BENCH_OPTS)] + [""]
    return "\n".join(o)


def key():
    o = ["# 1단계 문항 정답과 출처", "",
         "진행자용이다. 독자에게 보이면 안 된다. `python3 evals/human/make.py`가 만든다. 직접 고치지 말고 make.py를 고친다.", "",
         "글은 sonnet 출력이다. base는 일반 어시스턴트(30-31차 r1)다. kste는 33차 후보 규칙(라벨과 목록 서식)의 스킬과 짧은판을 설치한 Claude Code(agent+short)다. 글자 수는 공백을 포함한다.", "",
         "| 글 | 메모 | 표적 | A형 | B형 | base 글자 | kste 글자 |", "|---|---|---|---|---|---|---|"]
    for i, it in enumerate(ITEMS):
        o.append(f"| {i + 1} | `evals/scenarios/{it['sid']}.txt` | {it['risk']} | {version('A', i)} | {version('B', i)} "
                 f"| {len(it['base'])} | {len(it['kste'])} |")
    o.append("")
    for i, it in enumerate(ITEMS):
        o += [f"## 글 {i + 1} ({it['sid']})", ""]
        for j, (q, opts, ans, note) in enumerate(it["qs"]):
            o += [f"- {i + 1}-{j + 1}. {q} 정답: {ans}. {note}"]
        o += ["", f"base (`{src(it['sid'], it['run'], 'base')}`):", "", quote(it["base"]), "",
              f"kste (`{src(it['sid'], it['run'], 'kste')}`):", "", quote(it["kste"]), ""]
    o += ["## 기준 문장", "", "정답 없이 보기별 응답 수를 센다. 2번 문장은 P6 kste판의 첫 문장이다. "
          "그래서 P6 kste판을 읽은 형(" + ("A" if version("A", 3) == "kste" else "B") + "형)과 다른 형을 나눠 센다.", ""]
    o += [f"- {len(ITEMS) + 1}-{k + 1}. \"{s}\"" for k, s in enumerate(BENCH)]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    for it in ITEMS:
        it["base"] = take(it["sid"], it["run"], "base", it["base"])
        it["kste"] = take(it["sid"], it["run"], "kste", it["kste"])
        for v in ("base", "kste"):  # 요청자 메모와 코드 울타리가 남지 않았는지 본다.
            t = it[v]
            assert t and "```" not in t and "확인 필요" not in t and "바꾼 점" not in t and "수정한 점" not in t, (it["sid"], v)
        for q, opts, ans, _ in it["qs"]:
            assert not isinstance(opts, list) or all(c in "ABCD"[:len(opts)] for c in re.findall(r"\b[A-D]\b", ans)), (it["sid"], q)
    for f in "AB":
        assert sum(version(f, i) == "base" for i in range(len(ITEMS))) == len(ITEMS) // 2
        (OUT / f"form-{f}.md").write_text(form(f) + "\n", encoding="utf-8")
    (OUT / "key.md").write_text(key(), encoding="utf-8")
    # Worker가 읽는 문항 파일이다. 독자에게는 Worker가 판 하나의 글과 질문만 보낸다. 판 이름과 정답은 서버에만 있다.
    qtype = lambda o: "choice" if isinstance(o, list) else ("number" if o == "number" else "text")
    survey = {"na": NA, "items": [
        {"sid": it["sid"], "risk": it["risk"], "scene": it["scene"], "text": {"base": it["base"], "kste": it["kste"]},
         "qs": [{"n": f"{i + 1}-{j + 1}", "q": q, "type": qtype(opts), "opts": opts if isinstance(opts, list) else None,
                 "key": ["ABCD".index(c) for c in re.findall(r"\b[A-D]\b", ans)] if isinstance(opts, list) else ans,
                 "note": note, "control": f"{i + 1}-{j + 1}" in CONTROL}
                for j, (q, opts, ans, note) in enumerate(it["qs"])]}
        for i, it in enumerate(ITEMS)],
        "bench": [{"n": f"{len(ITEMS) + 1}-{k + 1}", "s": s, "q": BENCH_Q[k], "opts": BENCH_OPTS} for k, s in enumerate(BENCH)]}
    assert {q["n"] for it in survey["items"] for q in it["qs"] if q["control"]} == CONTROL
    (OUT / "site/survey.json").write_text(json.dumps(survey, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ok:", ", ".join(f"{it['sid']} base {len(it['base'])} kste {len(it['kste'])}" for it in ITEMS))
