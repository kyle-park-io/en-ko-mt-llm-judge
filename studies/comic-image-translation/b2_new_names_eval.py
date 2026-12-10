"""Question B2 next round (PLAN.md 13.1): did settling first-appearing names before translating bring
the names closer to the official Korean?

Counts, for every selected page and every reference name (cases/names.json) that first appears in
its episode (not in the prior-episode table) and occurs in the page's English (the case-free
substring test of names_for), whether the reference Korean occurs in the page's translation, for
claude-text-prior and claude-text-prior-new. For claude-text-prior-new it also counts whether the
rendering new_names.py chose occurs (adherence). The pass rate comes from the round-2 judge files
(judge-detection-r2-prior.csv, judge-detection-r2-prior-new.csv); passed means no major or
critical error, as in results/b1-prior-names.md. No model calls.

Usage: uv run python studies/comic-image-translation/b2_new_names_eval.py
"""
from __future__ import annotations

import csv
import json
from math import comb

from page_cases import HERE, RESULTS, TRANSLATIONS, prior_table_for, selected_pages

ENGINES = ("claude-text-prior", "claude-text-prior-new")


def mcnemar(b: int, c: int) -> float:
    m = b + c
    return min(1.0, 2 * sum(comb(m, i) for i in range(min(b, c) + 1)) / 2 ** m) if m else 1.0


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    ph, den = k / n, 1 + z * z / n
    mid, half = (ph + z * z / (2 * n)) / den, z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** 0.5) / den
    return mid - half, mid + half


def passed(file: str, engine: str) -> dict[str, bool]:
    rows = csv.DictReader((RESULTS / file).open())
    return {r["page"]: r["major_or_worse"] == "0" for r in rows
            if r["variant"] == f"engine:{engine}" and not r["error"]}


def main() -> None:
    gold = json.loads((HERE / "cases" / "names.json").read_text())
    chosen = json.loads((RESULTS / "new-names.json").read_text())
    pairs, hits, follow, differ = 0, {e: 0 for e in ENGINES}, [0, 0], []
    for p in selected_pages():
        known = {en.casefold() for en, _ in prior_table_for(p)}
        text = " ".join(p.en).casefold()
        news = [d for d in gold.get(p.episode, []) if d["en"].casefold() not in known and d["en"].casefold() in text]
        if not news:
            continue
        korean = {}
        for e in ENGINES:
            f = TRANSLATIONS / e / f"{p.page}.json"
            korean[e] = " ".join(json.loads(f.read_text())["korean"]) if f.exists() else None
        if any(v is None for v in korean.values()):
            continue
        picks = {d["en"].casefold(): d["ko"] for d in chosen.get(p.episode, [])}
        for d in news:
            pairs += 1
            for e in ENGINES:
                hits[e] += d["ko"] in korean[e]
            pick = picks.get(d["en"].casefold())
            if pick:
                follow[1] += 1
                follow[0] += pick in korean["claude-text-prior-new"]
                if pick != d["ko"]:
                    differ.append(f"{d['en']}: 정답 {d['ko']}, 정한 표기 {pick}")
    print(f"처음 나온 이름이 있는 페이지와 이름 쌍: {pairs}")
    for e in ENGINES:
        print(f"  {e}: 정답 표기가 번역문에 나온 쌍 {hits[e]}/{pairs} ({hits[e]/pairs:.1%})")
    print(f"  정한 표기가 있는 쌍 {follow[1]}개 가운데 번역문이 그 표기를 쓴 쌍 {follow[0]}")
    print(f"  정한 표기가 정답과 다른 쌍 {len(differ)}개")
    for line in sorted(set(differ)):
        print("   -", line)
    a, b = passed("judge-detection-r2-prior.csv", ENGINES[0]), passed("judge-detection-r2-prior-new.csv", ENGINES[1])
    both = sorted(set(a) & set(b))
    for name, d in ((ENGINES[0], a), (ENGINES[1], b)):
        k = sum(d[x] for x in both)
        lo, hi = wilson(k, len(both))
        print(f"{name}: 합격 {k}/{len(both)} ({k/len(both):.1%}, 95% 구간 {lo:.1%}\\~{hi:.1%})")
    only_a = sum(a[x] and not b[x] for x in both)
    only_b = sum(b[x] and not a[x] for x in both)
    print(f"McNemar 앞 에피소드 대응표만 합격 {only_a}, 새 이름까지 넣은 번역만 합격 {only_b}, p = {mcnemar(only_a, only_b):.4f}")


if __name__ == "__main__":
    main()
