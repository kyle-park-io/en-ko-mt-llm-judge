"""Step 4 result: does estimate-and-refine beat the one-instruction Claude engine (PLAN.md 13.3)?

Reads the same-day judge runs of both rows (results/<row>-same-r{1,2,3}-grades.claude-sonnet-5-5.csv)
and the raw judge answers (.work/grading/<row>-same-r{i}.claude-sonnet-5-5.jsonl). Prints, per run:
pass rates, the paired exact McNemar p, and the major-error counts by category, then the 13.3 verdict
(all three runs higher and non-overlapping ranges -> 이어 가기, else 멈춤). It also splits the posts the
refine step changed from the ones it left as they were.

Usage: uv run python studies/translation-quality-evaluation/refine_step4_summary.py
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = Path(__file__).parent / "results"
GRADING = ROOT / ".work" / "grading"
MODEL = "claude-sonnet-5-5"
BASE, NEW = "claude-opus-5-5-zeroshot", "claude-opus-5-5-refine"


def mcnemar(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n)


def passed(row: str, i: int) -> dict[str, bool]:
    f = RESULTS / f"{row}-same-r{i}-grades.{MODEL}.csv"
    return {r["item_id"]: r["passed"] == "True" for r in csv.DictReader(f.open()) if r["parsed"] == "True"}


def majors(row: str, i: int) -> Counter:
    out: Counter = Counter()
    for line in (GRADING / f"{row}-same-r{i}.{MODEL}.jsonl").open():
        for e in json.loads(line).get("errors") or []:
            if str(e.get("severity", "")).lower() in ("major", "critical"):
                out[str(e.get("category", "")).split("/")[0] + "/" + str(e.get("category", "")).split("/")[-1]] += 1
    return out


def main() -> None:
    changed = {json.loads(l)["item_id"]: json.loads(l)["changed"]
               for l in (ROOT / ".work" / "translations" / f"{NEW}.jsonl").open()}
    print(f"고쳐 쓰기가 바꾼 글: {sum(changed.values())}/{len(changed)}")
    rates = {BASE: [], NEW: []}
    print("| 회 | 제로샷 Claude | 고쳐 쓰기 | 제로샷 번역만 합격 | 고쳐 쓰기만 합격 | McNemar p | 바꾼 글의 합격(제로샷 → 고쳐 쓰기) |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for i in (1, 2, 3):
        a, b = passed(BASE, i), passed(NEW, i)
        common = sorted(set(a) & set(b))
        ra, rb = sum(a[k] for k in common) / len(common), sum(b[k] for k in common) / len(common)
        rates[BASE].append(ra)
        rates[NEW].append(rb)
        only_a = sum(a[k] and not b[k] for k in common)
        only_b = sum(b[k] and not a[k] for k in common)
        ch = [k for k in common if changed.get(k)]
        print(f"| {i} | {100 * ra:.1f}% | {100 * rb:.1f}% | {only_a} | {only_b} | {mcnemar(only_a, only_b):.3f} | "
              f"{sum(a[k] for k in ch)}/{len(ch)} → {sum(b[k] for k in ch)}/{len(ch)} |")
    higher = all(y > x for x, y in zip(rates[BASE], rates[NEW]))
    apart = min(rates[NEW]) > max(rates[BASE])
    print(f"세 번 모두 높음: {higher}, 범위가 겹치지 않음: {apart} -> {'이어 가기(갈렸다)' if higher and apart else '멈춤(판정 변동 안의 차이)'}")
    print("\n주요 오류 갈래(세 번 합)")
    tot = {row: sum((majors(row, i) for i in (1, 2, 3)), Counter()) for row in (BASE, NEW)}
    print("| 갈래 | 제로샷 Claude | 고쳐 쓰기 |")
    print("| --- | --- | --- |")
    for cat in sorted(set(tot[BASE]) | set(tot[NEW]), key=lambda c: -tot[BASE][c] - tot[NEW][c]):
        print(f"| {cat} | {tot[BASE][cat]} | {tot[NEW][cat]} |")
    print(f"| 합 | {sum(tot[BASE].values())} | {sum(tot[NEW].values())} |")


if __name__ == "__main__":
    main()
