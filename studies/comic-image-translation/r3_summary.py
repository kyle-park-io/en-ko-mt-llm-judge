"""Round-3 judge (docs/program/PLAN.md 9.3 items 1 and 2): pass rate per target and run, the spread
over three same-day runs, and the share of pages with the same verdict in all three runs.

Reads results/judge-detection-r3.csv (judge_pages.py --judge claude-r3 --repeat 3). A page passes
when the judge finds no major or critical error. Rows with an error are left out and counted.

Also prints the PLAN 9.3 checks: the official Korean's pass rate in run 1 against the 70.0% bar, and
for each pair asked about (B1 name table, B2 new names, B3 image to the translator) whether all
three runs point the same way with non-overlapping ranges.

Usage: uv run python studies/comic-image-translation/r3_summary.py
"""
from __future__ import annotations

import csv
from collections import defaultdict

from page_cases import RESULTS

TARGETS = ["claude-text", "claude-image", "claude-text-prior", "claude-text-prior-new", "claude-text-names",
           "claude-image-names", "opus-mt", "official", "seed-base", "seed-lora"]
PAIRS = [("B1 앞 에피소드 대응표", "claude-text", "claude-text-prior"),
         ("B2 새 이름까지 정하기", "claude-text-prior", "claude-text-prior-new"),
         ("B3 번역에 이미지", "claude-text", "claude-image"),
         ("정답 대응표(상한)", "claude-text", "claude-text-names"),
         ("B4 SEED 미세 조정", "seed-base", "seed-lora")]


def main() -> None:
    verdict = defaultdict(dict)  # (target, run) -> page -> passed
    errors = 0
    files = [RESULTS / "judge-detection-r3.csv", RESULTS / "judge-detection-r3-seed.csv"]  # SEED graded apart
    rows = [r for f in files if f.exists() for r in csv.DictReader(f.open())]
    for r in rows:
        if r["error"]:
            errors += 1
            continue
        verdict[(r["variant"].removeprefix("engine:"), r["run"])][r["page"]] = r["major_or_worse"] == "0"
    runs = sorted({run for _, run in verdict})
    rates = {}
    print(f"판정 오류로 뺀 줄 {errors}개, 회차 {', '.join(runs)}")
    print("| 대상 | 페이지 | " + " | ".join(f"{run}회 통과율" for run in runs) + " | 세 번 판정이 같은 페이지 |")
    print("| --- | --- | " + " | ".join("---" for _ in runs) + " | --- |")
    for t in TARGETS:
        per = [verdict.get((t, run), {}) for run in runs]
        if not per[0]:
            continue
        rates[t] = [sum(v.values()) / len(v) if v else None for v in per]
        common = set.intersection(*(set(v) for v in per)) if all(per) else set()
        same = sum(len({v[p] for v in per}) == 1 for p in common)
        cells = " | ".join(f"{100 * x:.1f}%({sum(v.values())}/{len(v)})" if x is not None else "-"
                           for x, v in zip(rates[t], per))
        print(f"| {t} | {len(per[0])} | {cells} | {same}/{len(common)} |")
    if "official" in rates:
        r1 = rates["official"][0]
        print(f"\n기준 1: 공식 번역 1회 통과율 {100 * r1:.1f}%, 70.0% 이상이면 3회차를 주 판정으로 씀 -> "
              f"{'주 판정' if r1 >= 0.70 else '2회차와 함께 씀'}")
    for name, a, b in PAIRS:
        if a not in rates or b not in rates or None in rates[a] + rates[b]:
            continue
        if len(runs) < 3 or any(len(verdict[(t, run)]) < len(verdict[(t, runs[0])]) for t in (a, b) for run in runs):
            print(f"기준 2 {name}: 세 번 모두 같은 페이지 수를 판정하기 전이라 판단하지 않음")
            continue
        diffs = [y - x for x, y in zip(rates[a], rates[b])]
        same_dir = all(d > 0 for d in diffs) or all(d < 0 for d in diffs)
        apart = max(rates[a]) < min(rates[b]) or max(rates[b]) < min(rates[a])
        print(f"기준 2 {name}: {a} {[round(100 * x, 1) for x in rates[a]]} 와 {b} {[round(100 * x, 1) for x in rates[b]]}, "
              f"{'갈렸다' if same_dir and apart else '판정 변동 안의 차이'}")


if __name__ == "__main__":
    main()
