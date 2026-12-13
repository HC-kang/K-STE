"""같은 독자의 두 판단을 비교하고, 다른 독자에게는 같은 글의 두 판을 맞바꿔 준다."""

import argparse
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMS = "ABCD"
PROTOCOL = 1


def validate(pairs):
    seen = set()
    tasks = set()
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("짝을 한 개 이상 넣는다.")
    for n, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{n}번째 짝에 글을 두 개 넣는다.")
        for item in pair:
            if not isinstance(item, dict) or not all(
                isinstance(item.get(key), str) and item[key].strip()
                for key in ("id", "task", "source", "before", "after", "reason", "gold")
            ):
                raise ValueError(f"{n}번째 짝의 자료, 글, 질문, 근거를 확인한다.")
            name, options = item["id"], item.get("choices")
            if name == "전체" or name in seen or not re.fullmatch(r"[가-힣a-zA-Z0-9_-]+", name):
                raise ValueError(f"{n}번째 짝의 id가 잘못됐거나 중복됐다.")
            if (
                not isinstance(options, list)
                or len(options) != 2
                or any(not isinstance(v, str) or not v.strip() for v in options)
                or options[0].strip() == options[1].strip()
                or item["gold"] not in ("A", "B", "C")
            ):
                raise ValueError(f"{name}의 보기와 정답을 확인한다.")
            seen.add(name)
            task = " ".join(item["task"].split())
            if task in tasks:
                raise ValueError("같은 상황을 두 번 보여 주면 안 된다.")
            tasks.add(task)
    return pairs


def plan(pairs, form):
    # 한 독자는 한 짝에서 원문과 수정본을 한 편씩 읽는다. 두 글을 떨어뜨려 배치한다.
    if form not in list(FORMS):
        raise ValueError("질문지 번호 오류")
    order = []
    for half in range(2):
        for i, pair in enumerate(pairs):
            member = (half + i // 2) % 2
            arm = (half + i + int(form in "BD")) % 2
            order.append((i, pair[member], arm))
    return order[::-1] if form in "CD" else order


def packet(pairs, form):
    return [
        {"task": item["task"], "text": item[("before", "after")[arm]], "choices": item["choices"]}
        for _, item, arm in plan(pairs, form)
    ]


def study(pairs):
    template = (HERE / "effort.html").read_text(encoding="utf-8")
    data = [PROTOCOL, pairs, [packet(pairs, f) for f in FORMS], template]
    tag = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]
    return tag, template


def make(folder, pairs):
    run, template = study(pairs)
    folder.mkdir(parents=True, exist_ok=False)
    for form in FORMS:
        body = json.dumps({"run": run, "form": form, "items": packet(pairs, form)}, ensure_ascii=False)
        marker = 'id="packet">null</script>'
        if template.count(marker) != 1:
            raise ValueError("서식에 자료를 넣을 자리가 없다.")
        html = template.replace(marker, 'id="packet">' + body.replace("<", r"\u003c") + "</script>")
        (folder / f"{form}.html").write_text(html, encoding="utf-8")
    return run


def parse(code, tag, pairs):
    if code.count(".") != 1 + 2 * len(pairs):
        raise ValueError("응답 수 오류")
    run, form, *values = code.split(".")
    if run != tag:
        raise ValueError("시험 번호 오류")
    rows = []
    for (i, item, arm), value in zip(plan(pairs, form), values):
        if not re.fullmatch(r"[ABC][012x][01]-[1-9][0-9]{0,11}", value):
            raise ValueError(f"{item['id']}의 응답 형식 오류")
        answer, reread, flag = value[:3]
        rows.append(
            {
                "form": form,
                "pair": i,
                "id": item["id"],
                "arm": arm,
                "ms": int(value[4:]),
                "correct": int(item["gold"] == answer),
                "unsupported": int(item["gold"] == "C" and answer != "C"),
                "withheld": int(item["gold"] != "C" and answer == "C"),
                "reread": reread,
                "paused": flag == "1",
            }
        )
    return rows


def blocks(lines, tag, pairs):
    """입력 한 행은 사전에 배정한 두 사람이다. 사후에 순서대로 짝을 만들지 않는다."""
    seen = set()
    groups = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        codes = line.split()
        if len(codes) not in (1, 2):
            raise ValueError(f"{number}행에 한 조만 넣는다.")
        group = []
        for code in codes:
            if code in seen:
                raise ValueError(f"{number}행에 중복 응답이 있다.")
            seen.add(code)
            try:
                group.append(parse(code, tag, pairs))
            except ValueError as error:
                raise ValueError(f"{number}행 {error}") from error
        if len(group) == 2 and {r[0]["form"] for r in group} not in (set("AB"), set("CD")):
            raise ValueError(f"{number}행은 서로 판을 맞바꾼 조가 아니다.")
        groups.append(group)
    if not groups:
        raise ValueError("응답이 없다.")
    return groups


def difference(block, value):
    # 원문과 수정본을 모두 읽은 두 사람의 차이를 같은 가중치로 평균한다.
    return statistics.mean((1 if r["arm"] else -1) * value(r) for r in block) * 2


def time_check(sample):
    """판단 시간 비율과 특정 독자 조 또는 특정 업무 쌍을 뺐을 때의 범위다."""
    if not sample:
        return None, None, None
    logs = [difference(block, lambda r: math.log(r["ms"])) for block in sample]
    total = math.fsum(logs)

    def omit_one(key):
        buckets = {}
        for block, value in zip(sample, logs):
            buckets.setdefault(block[0][key], []).append(value)
        if len(buckets) < 2:
            return None
        ratios = [
            math.exp((total - math.fsum(values)) / (len(logs) - len(values)))
            for values in buckets.values()
        ]
        return min(ratios), max(ratios)

    return math.exp(total / len(logs)), omit_one("group"), omit_one("pair")


def compare(groups, pairs):
    # 한 조 × 한 사례쌍의 네 응답을 함께 넣거나 함께 뺀다. 독자와 글의 구성이 양쪽에서 같다.
    blocks4 = [
        [{**r, "group": j} for participant in group for r in participant if r["pair"] == i]
        for j, group in enumerate(groups)
        if len(group) == 2
        for i in range(len(pairs))
    ]
    clean = [b for b in blocks4 if not any(r["paused"] for r in b)]
    right = [b for b in clean if all(r["correct"] for r in b)]
    known = [b for b in clean if all(r["reread"] != "x" for r in b)]

    def delta(sample, value):
        return statistics.mean(difference(b, value) for b in sample) if sample else None

    time, omit_group, omit_pair = time_check(clean)
    right_time, right_omit_group, right_omit_pair = time_check(right)

    return {
        "blocks": len(blocks4),
        "clean": len(clean),
        "right": len(right),
        "known": len(known),
        "accuracy": delta(blocks4, lambda r: r["correct"]),
        "time": time,
        "right_time": right_time,
        "omit_group": omit_group,
        "omit_pair": omit_pair,
        "right_omit_group": right_omit_group,
        "right_omit_pair": right_omit_pair,
        "reread": delta(known, lambda r: r["reread"] != "0"),
        "clean_accuracy": delta(clean, lambda r: r["correct"]),
        "unsupported": sum((1 if r["arm"] else -1) * r["unsupported"] for b in blocks4 for r in b),
    }


def analyze(lines, tag, pairs):
    groups = blocks(lines, tag, pairs)
    rows = [r for group in groups for participant in group for r in participant]
    print(
        "질문지별 독자 수",
        {f: sum(user[0]["form"] == f for group in groups for user in group) for f in FORMS},
    )
    print("한 명만 응답한 조", sum(len(g) == 1 for g in groups))
    print("전체 자료 / 사례 판 정답/답 근거밖판단 잘못된유보 중단 재독0/1/2이상/모름")
    for name in [item["id"] for pair in pairs for item in pair] + [None]:
        for arm in (0, 1):
            part = [r for r in rows if r["arm"] == arm and (name is None or r["id"] == name)]
            if part:
                print(
                    name or "전체",
                    ("원문", "수정본")[arm],
                    f"{sum(r['correct'] for r in part)}/{len(part)}",
                    *(sum(r[k] for r in part) for k in ["unsupported", "withheld", "paused"]),
                    "/".join(str(sum(r["reread"] == x for r in part)) for x in "012x"),
                )
    out = compare(groups, pairs)
    if not out["blocks"]:
        print("두 사람이 모두 응답한 조가 없어 같은 독자 안에서 판을 비교하지 않는다.")
        return

    def fmt(key, unit="%p"):
        return "-" if out[key] is None else f"{100 * out[key]:+.1f}{unit}"

    def speed(key):
        return "-" if out[key] is None else f"{100 * out[key]:.1f}%"

    print("두 사람이 모두 응답한 조에서 한 조와 한 사례쌍을 한 묶음으로 센다.")
    print(
        "전체 묶음",
        out["blocks"],
        "정답률 차이",
        fmt("accuracy"),
        "근거 밖 판단 건수 차이",
        out["unsupported"],
    )
    print(
        "중단 없는 묶음",
        out["clean"],
        "정답률 차이",
        fmt("clean_accuracy"),
        "원문 대비 시간",
        speed("time"),
    )
    print("중단 없이 모두 맞힌 묶음", out["right"], "원문 대비 시간", speed("right_time"))
    print("중단과 재독 미상이 없는 묶음", out["known"], "한 번 이상 다시 읽은 비율 차이", fmt("reread"))
    print("차이는 수정본에서 원문을 뺀 값이다. 시간은 비율의 기하평균이며 100%면 같다.")
    # 한 조의 두 사람을 같이 빼야 남은 응답의 판 배정이 유지된다.
    print("한 조나 한 사례쌍씩 빼고 다시 구한 시간 비율의 범위다. 신뢰구간이 아니다.")
    incomplete = sensitive = False
    for prefix, label in [("", "중단 없음"), ("right_", "모두 정답")]:
        for subset, unit in [("group", "독자 조"), ("pair", "사례쌍")]:
            limits = out[prefix + "omit_" + subset]
            if limits is None:
                print(label, unit, "비교 자료 부족")
                incomplete = True
                continue
            low, high = limits
            print(label, unit, f"{low:.1%}-{high:.1%}")
            if low < 1 - 1e-9 <= high or low <= 0.9 + 1e-9 < high:
                sensitive = True
    if out["accuracy"] < 0 or out["unsupported"] > 0 or (out["clean_accuracy"] or 0) < 0:
        print("정확도가 낮아졌거나 근거 밖 판단이 늘었다. 시간 단축을 개선으로 해석하면 안 된다.")
    if sensitive:
        print(
            "어느 조나 사례를 빼느냐에 따라 시간 단축 여부나 10% 목표 판정이 달라진다. 결론을 보류한다."
        )
    if incomplete or not out["right"] or (out["time"] - 1) * (out["right_time"] - 1) < 0:
        print("시간 비교에 필요한 자료가 부족하거나 지표 방향이 엇갈린다.")
    if out["reread"] is None:
        print("재독 여부를 비교할 묶음이 없다.")
    elif out["reread"] > 0:
        print("수정본에서 다시 읽은 비율이 높다. 근거를 찾기 어려웠는지 확인한다.")
    print("원인 조사용 결과다. 독자 전체에 대한 효과를 판정하지 않는다.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make", "score"])
    parser.add_argument("path", type=Path, help="새 질문지 폴더 또는 응답 파일")
    parser.add_argument("--pairs", type=Path, default=HERE / "work.json")
    args = parser.parse_args()
    pairs = validate(json.loads(args.pairs.read_text(encoding="utf-8")))
    if args.action == "make":
        print(make(args.path, pairs), args.path)
    else:
        analyze(args.path.read_text(encoding="utf-8").splitlines(), study(pairs)[0], pairs)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from error
