"""Compare the two annotations of the 42 human edits and print Cohen's kappa.

Annotator 1: results/herald-edits.csv, column 오류 갈래 (laptop session, 2026-12-03), one set of
             categories per post, mapped to MQM with the table in desktop request 2026-12-03 section 3.3.
Annotator 2: results/herald-edits-annotation.csv (claude-sonnet-5-5 through annotate_herald_edits.py),
             one category per edited span.
Annotator 1 labelled posts, not spans, so the comparison is per post:
- main category: the first category present in the Freitag et al. 2021 order (Accuracy, Linguistic
  conventions, Terminology, Style, Locale conventions, ...). A post whose spans annotator 2 all called
  "No error" has the main category "No error"; annotator 1 had no such label.
- presence: for each category, whether the post has at least one span of it (a yes/no kappa per category).
Reference for the size of kappa: Lommel, Popović, Burchardt 2014 report MQM inter-annotator kappa
0.18 to 0.36, mean 0.30.
Run: uv run python studies/translation-quality-evaluation/agreement_herald_edits.py
"""
import collections
import csv
from pathlib import Path

here = Path(__file__).parent
ORDER = ["Input failure", "Accuracy", "Linguistic conventions", "Terminology", "Style", "Locale conventions",
         "Audience appropriateness", "Design and markup"]
MAP = {"용어: 업계 용어": "Terminology", "용어: 고유명사와 계정 표기": "Terminology", "문체: 채널 문구": "Style",
       "로케일: 링크를 한국 계정 글로 바꾸기": "Locale conventions", "유창성: 조사, 어순, 낱말": "Linguistic conventions",
       "정확성: 뜻이 흐림": "Accuracy", "정확성: 덧붙임": "Accuracy", "입력: 원문 수집 실패": "Input failure"}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main_of(cats):
    for c in ORDER:
        if c in cats:
            return c
    return "No error"


first = {int(r["번호"]): {MAP[x.strip()] for x in r["오류 갈래"].split(";")}
         for r in csv.DictReader((here / "results" / "herald-edits.csv").open(encoding="utf-8"))}
second_spans = collections.defaultdict(list)
for r in csv.DictReader((here / "results" / "herald-edits-annotation.csv").open(encoding="utf-8")):
    second_spans[int(r["번호"])].append(r)
second = {n: {s["MQM 갈래"] for s in spans if s["MQM 갈래"] != "No error"} for n, spans in second_spans.items()}
posts = sorted(set(first) & set(second))
print(f"두 주석자가 모두 판정한 글: {len(posts)}건 (첫 주석자 {len(first)}건, 둘째 {len(second)}건)")

a = [main_of(first[n]) for n in posts]
b = [main_of(second[n]) for n in posts]
po, k = kappa(a, b)
print(f"\n글 단위 주 갈래: 일치 {po:.3f}, kappa {k:.3f}")
print("주 갈래 교차표(행: 첫 주석자, 열: 둘째 주석자)")
cols = [c for c in ORDER + ["No error"] if c in set(a) | set(b)]
print("\t".join(["", *cols]))
for r_ in cols:
    if r_ in a:
        print("\t".join([r_, *[str(sum(1 for x, y in zip(a, b) if x == r_ and y == c)) for c in cols]]))

print("\n갈래마다 있고 없음(글 단위)")
for c in ORDER[1:6]:
    xa = [c in first[n] for n in posts]
    xb = [c in second[n] for n in posts]
    po, k = kappa(xa, xb)
    print(f"{c}\t첫 {sum(xa)}건\t둘째 {sum(xb)}건\t일치 {po:.3f}\tkappa {k:.3f}")

counts = collections.Counter(s["MQM 갈래"] for spans in second_spans.values() for s in spans)
need = collections.Counter((s["언어 기준 필요성"], s["채널 기준 필요성"]) for spans in second_spans.values() for s in spans)
print(f"\n둘째 주석자 구간 {sum(counts.values())}개의 갈래: {dict(counts.most_common())}")
print(f"둘째 주석자 구간의 필요성(언어, 채널): {dict(need.most_common())}")
print("\n갈린 글(번호, 첫 주 갈래, 둘째 주 갈래, 둘째의 구간 갈래)")
for n, x, y in zip(posts, a, b):
    if x != y:
        print(n, x, y, [s["MQM 갈래"] for s in second_spans[n]], sep="\t")

# Adjudication of the posts where the main categories differ (desktop request 2026-12-03, section 3.3
# step 3), by three rules from section 3.1:
# R1 Terminology, Style and Locale conventions count only where the edit follows the channel standard
#    the requester set (rules/herald-standard.toml, standards 1 to 4): MQM defines them against
#    "organizational" terminology and style guides. rules/herald-rules.toml was learned from the edits
#    themselves and is not that standard.
# R2 A draft that is correct in context is not an error (Freitag et al. 2021 table 12); the edit is a
#    preferential change (de Almeida & O'Brien 2010).
# R3 Of the categories left, the post's main category is the first in the Freitag order.
# The adjudicated value may be neither annotator's main category when R2 rules out both (posts 5).
ADJUDICATED = {
    2: ("Accuracy", "초안이 'long after it shuts'의 long을 빠뜨렸고(Omission), 「종목→토큰화 주식」은 기준 밖이라 R1에서 빠진다"),
    3: ("No error", "문맥에서 같은 뜻의 표현 바꾸기라 R2로 취향 수정"),
    5: ("No error", "「결합된 유동성」이 앞 문장의 두 유동성을 받아 combined depth를 문맥에서 전하고, 나머지는 어색함을 고친 취향 수정이라 R2"),
    6: ("No error", "「생애주기→라이프사이클」은 사람 수정에서 뽑은 규칙에만 있고 요청자 기준에 없어 R1, 초안도 맞아 R2"),
    7: ("No error", "조사와 동사 고르기로 초안이 문법과 뜻 모두 맞아 R2"),
    8: ("Style", "「세부 … 확인할 수 있습니다」가 기준 3을 어겼고 링크도 기준 4를 어겼다. R3으로 Style이 먼저"),
    9: ("No error", "낱말 고르기로 초안이 맞아 R2"),
    10: ("No error", "「기존 거래소 밖에서도」가 'beyond the trading floor'를 그대로 옮겨 문맥에서 맞아 R2"),
    12: ("No error", "주어와 동사 구조를 바꾼 취향 수정이라 R2"),
    13: ("No error", "「손꼽히는」이 'one of the largest'를 문맥에서 전해 R2"),
    14: ("Locale conventions", "본 계정 글 링크를 한국 계정 글로 바꾸는 기준 4이고, 나머지는 취향 수정이라 R2"),
    17: ("No error", "조사와 동사를 바꾼 취향 수정이라 R2"),
    18: ("No error", "「이용할 수 있습니다→지원합니다」는 기준 밖이고 초안도 맞아 R1, R2"),
    19: ("No error", "「프리 IPO 단계에 접근」이 뜻이 맞는 직역이라 R2"),
    20: ("No error", "「숫자→수치」, 「글→아티클」은 기준 밖이고 초안도 맞아 R1, R2"),
    22: ("No error", "원문이 이름만 적었고 계정 표기는 기준에 없어 R1, R2"),
    23: ("Accuracy", "원문 'Join us'의 초대를 초안이 「행사는 … 열립니다」로 알림으로 바꿨다(Mistranslation)"),
    24: ("No error", "「출시되었습니다」가 'went live'를 맞게 옮겼고 「라이브로 제공」은 기준에 없어 R1, R2"),
    25: ("No error", "「마켓」과 「시장」 모두 맞고 기준에 없어 R1, R2"),
    26: ("Accuracy", "'xStocks on Mantle'을 「맨틀의 xStocks」로 옮겨 소유로 읽힌다(Mistranslation)"),
    27: ("Style", "링크 앞 안내 문구가 기준 3을 어겼다"),
    30: ("Accuracy", "원문에 없는 한국어 이름 「젬마」를 계정 이름에서 짐작해 더했다(Addition)"),
    31: ("Style", "안내 문구(기준 3)와 링크(기준 4)를 모두 어겼고 R3으로 Style이 먼저"),
    32: ("Accuracy", "원문에 없는 이름 「젬마」를 더했다(Addition)"),
    35: ("No error", "초안이 문법과 뜻 모두 맞아 R2"),
    36: ("No error", "초안이 문법과 뜻 모두 맞아 R2"),
    38: ("Accuracy", "원문에 없는 이름 「젬마」를 더했다(Addition)"),
    40: ("Terminology", "「맨틀 슈퍼 포탈」, 「맨틀 RWA 데이」가 기준 1의 음역이다"),
    41: ("Accuracy", "원문에 없는 음역 「바이리얼」을 계정 이름에 붙였다(Addition)"),
}
LAPTOP_SECOND = {2: "Terminology", 4: "Terminology", 10: "No error", 13: "Accuracy", 15: "Terminology",
                 19: "No error", 24: "Style", 31: "Locale conventions", 37: "Accuracy", 40: "Terminology"}

disputed = [n for n, x, y in zip(posts, a, b) if x != y]
assert sorted(disputed) == sorted(ADJUDICATED), (sorted(set(disputed) ^ set(ADJUDICATED)))
final = {n: (ADJUDICATED[n][0] if n in ADJUDICATED else y) for n, y in zip(posts, b)}
print("\n판정한 뒤 글마다 주 갈래:", dict(collections.Counter(final.values()).most_common()))
print("판정이 첫 주석자를 고른 글", sum(final[n] == x for n, x in zip(posts, a) if n in ADJUDICATED),
      "둘째를 고른 글", sum(final[n] == y for n, y in zip(posts, b) if n in ADJUDICATED),
      "둘 다 아닌 글", sum(final[n] not in (x, y) for n, x, y in zip(posts, a, b) if n in ADJUDICATED))
print("\n노트북 두 번째 판정(요청서 3.2절) 10건과 견줌(번호, 3.2절, 첫, 둘째, 판정)")
for n, v in LAPTOP_SECOND.items():
    i = posts.index(n)
    print(n, v, a[i], b[i], final[n], sep="\t")
print("3.2절과 같은 판정", sum(final[n] == v for n, v in LAPTOP_SECOND.items()), "/", len(LAPTOP_SECOND))


def needs(n):
    spans = second_spans[n]
    lang = "필요" if final[n] in ("Accuracy", "Linguistic conventions", "Input failure") else "취향"
    chan = "필요" if any(s["채널 기준 필요성"] == "essential" for s in spans) and final[n] != "No error" else "해당 없음"
    return lang, chan


if "--write" in __import__("sys").argv:
    path = here / "results" / "herald-edits.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[*[k for k in rows[0] if k not in ("MQM 갈래", "언어 기준 필요성", "채널 기준 필요성")],
                                          "MQM 갈래", "언어 기준 필요성", "채널 기준 필요성"])
        w.writeheader()
        for r in rows:
            n = int(r["번호"])
            lang, chan = needs(n)
            w.writerow({**r, "MQM 갈래": final[n], "언어 기준 필요성": lang, "채널 기준 필요성": chan})
    print(f"\n{path}에 세 열을 썼습니다")
    print("필요성(언어, 채널):", dict(collections.Counter(needs(n) for n in posts).most_common()))
