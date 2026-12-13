"""원문 위치로 단서를 추적한다. 가린 조각을 붙여 새 단어를 만들지 않는다."""

import csv
import hashlib
import itertools
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
X15 = HERE.parent / "X15-structure" / "out"
X16 = HERE.parent / "X16-gaejo" / "out"
READER = HERE.parent.parent
VERSIONS = ["base", "full-old", "full-new", "bluf"]


def load_original():
    """기존 읽기 모듈이 만든 빈 작업 폴더만 정리하고 이 프로세스의 검색 경로를 복원한다."""
    paths = sys.path.copy()
    loaded = set(sys.modules)
    try:
        sys.path.insert(0, str(X15.parent))
        module = import_module("degrade")
    finally:
        sys.path[:] = paths
    for dependency in (module, module.R):
        if dependency.__name__ not in loaded:
            Path(dependency.EMPTY).rmdir()
    return module


old = load_original()
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+\S")
LABEL = re.compile(r"^\s*\*\*[^*]+\*\*\s*$")
SKIP_CHARS = frozenset("*#|`")


def read_pairs():
    entries = defaultdict(list)
    with (HERE / "pairs.tsv").open(encoding="utf8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = (row["id"], int(row["question"]), row["version"])
            entry = (row["actor"], row["task"])
            if entry in entries[key]:
                raise ValueError(f"중복 표시 {key} {entry}")
            entries[key].append(entry)
    return dict(entries)


def locate(text, ref):
    """예: ‘진도겸@2’는 두 번째 ‘진도겸’을 뜻한다. 공백은 분량과 판정에서 뺀다."""
    word, _, n = ref.partition("@")
    matches = list(re.finditer(re.escape(word), text))
    if not word or (not n and len(matches) != 1) or not 1 <= int(n or 1) <= len(matches):
        raise ValueError(f"표시의 위치를 확정할 수 없다. {ref!r}, {len(matches)}회")
    start = matches[int(n or 1) - 1].start()
    found = frozenset(start + i for i, ch in enumerate(word) if not ch.isspace() and ch not in SKIP_CHARS)
    if not found:
        raise ValueError("표현에 글자가 없다")
    return found


def pair_state(pairs, seen):
    if any(person <= seen and task <= seen for person, task in pairs):
        return "both"
    if any(task <= seen for _, task in pairs):
        return "unpaired"
    return "no_task"


def lines(text):
    return list(re.finditer(r"[^\r\n]+", text))


def outline(text, labels=False):
    """마크다운 소제목과 본문의 범위를 구한다. 문서 제목(#)은 소제목으로 세지 않는다."""
    markers = []
    for line in lines(text):
        m = HEADING.match(line.group())
        if m:
            markers.append((line, len(m[1])))
        elif labels and LABEL.fullmatch(line.group()):
            markers.append((line, 2))
    for i, (line, depth) in enumerate(markers):
        if depth == 1:
            continue
        stop = next((other.start() for other, d in markers[i + 1 :] if d <= depth), len(text))
        yield range(*line.span()), range(line.start(), stop)


def route(question, text, scope, pairs, by_role):
    """질문과 소제목만으로 최대 한 절을 고른 다음, 그 절의 원문에서 짝을 찾는다."""

    def clean(s):
        return "".join(c for c in s.casefold() if c.isalnum())

    if not scope:
        return "na"
    candidates = [(clean(text[h.start : h.stop]), r) for h, r in scope]
    roles = [r for heading, r in candidates if "담당" in heading or "역할" in heading]
    if by_role and roles:
        best = roles
    else:
        q = clean(question)
        matches = [
            (SequenceMatcher(None, q, h, autojunk=False).find_longest_match().size, r)
            for h, r in candidates
        ]
        top = max(n for n, _ in matches)
        best = [r for n, r in matches if top >= 2 and n == top]
    if len(best) != 1:
        return "unresolved"
    return "both" if pair_state(pairs, set(best[0])) == "both" else "miss"


def glyphs(text):
    """간이 분량 기준이다. 브라우저에 그려진 글자 수나 화면 폭을 뜻하지 않는다."""
    return [
        [i for i in range(*line.span()) if not text[i].isspace() and text[i] not in SKIP_CHARS]
        for line in lines(text)
    ]


def budget(rows, n, across=False):
    """원문 순서 또는 각 줄의 첫 글자, 각 줄의 둘째 글자 순으로 n자만 남긴다."""
    if n < 0:
        raise ValueError("음수 분량")
    if across:
        rows = itertools.zip_longest(*rows)
    order = (i for row in rows for i in row if i is not None)
    result = set(itertools.islice(order, n))
    if len(result) != n:
        raise ValueError(f"분량 부족 {len(result)}/{n}")
    return result


def unit_ranges(text):
    pos = 0
    result = []
    for unit in old.units(text):
        start = text.index(unit, pos)
        if text[pos:start].strip():
            raise ValueError("원문과 단위 불일치")
        pos = start + len(unit)
        result.append(range(start, pos))
    if text[pos:].strip():
        raise ValueError("마지막 단위 누락")
    return result


def legacy(text, mid, units):
    """X15에서 조각을 뽑은 원래 위치를 복원한다. 다시 만든 입력도 함께 돌려준다."""
    kept = [
        u for i, u in enumerate(units) if int(hashlib.md5(f"{mid}|{i}".encode()).hexdigest(), 16) % 2 == 0
    ]
    scan, positions = [], set()
    for line in lines(text):
        if not line.group().strip():
            continue
        label = old.LABEL.match(line.group())
        chars = line.group() if label else line.group()[:20]
        scan.append(chars if label else chars + "…")
        positions.update(range(line.start(), line.start() + len(chars)))
    yield "head", text[: old.R.SKIM_CHARS], set(range(min(len(text), old.R.SKIM_CHARS)))
    yield (
        "skip",
        "\n".join(text[u.start : u.stop] for u in kept),
        set(itertools.chain.from_iterable(kept)),
    )
    yield "scan", "\n".join(scan), positions
    yield "keyword", old.keyword(text), None  # 이 변환은 단어를 바꾸고 순서를 옮긴다.
    yield "full", text, set(range(len(text)))


def unit_pairs(pairs, units):
    def indices(fragment):
        seen = frozenset(i for i, u in enumerate(units) if any(p in u for p in fragment))
        if not seen or any(not any(p in units[i] for i in seen) for p in fragment):
            raise ValueError("문장에 속하지 않는 단서")
        return seen

    return [(indices(person), indices(task)) for person, task in pairs]


def skip_states(pairs, p):
    """각 단위를 독립적으로 확률 p로 읽는다. 단서가 걸친 모든 경우의 확률을 더한다."""
    if not 0 <= p <= 1:
        raise ValueError("읽을 확률은 0과 1 사이다")
    relevant = sorted(set().union(*(x for pair in pairs for x in pair)))
    counts = Counter()
    for k in range(len(relevant) + 1):
        weight = p**k * (1 - p) ** (len(relevant) - k)
        for chosen in itertools.combinations(relevant, k):
            counts[pair_state(pairs, set(chosen))] += weight
    return counts


def intermittent(pairs, n):
    for p in (0.25, 0.50, 0.75):
        yield f"독립 {p:.0%}", skip_states(pairs, p)
    alt = [set(range(start, n, 2)) for start in (0, 1)]
    width = max(1, n // 2)
    blocks = [set(range(n)) - set(range(i, i + width)) for i in range(n - width + 1)]
    for name, samples in [("한 칸씩 건너뛰기", alt), ("연속 절반 누락", blocks)]:
        counts = Counter(pair_state(pairs, kept) for kept in samples)
        yield name, Counter({key: val / len(samples) for key, val in counts.items()})
