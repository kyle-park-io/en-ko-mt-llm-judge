"""Same-day spread of the GEMBA-MQM judge on the 133 production posts (docs/program/PLAN.md 9.3 item 2).

Four rows were graded three times on 2026-12-08 with the same judge (claude-sonnet-5-5) and prompt:
the production drafts, the drafts with the rules layer, the one-instruction Claude engine and opus-mt
(grade_production_drafts.py --translations <row>-same-r1, -r2, -r3). A fifth row, the one-instruction
engine plus estimate-and-refine (PLAN.md 13.3), was graded the same way later that day. A sixth row,
MADLAD-400-3B, was graded three times in a row on 2026-12-10 (02:09 to about 02:52): its runs are
same-day among themselves but on a different day from the other rows, so its range is compared with
theirs only with that caveat. Per row: pass rate per run, the
range, and the share of posts with the same verdict in all three runs. A difference between two rows
counts as separated only when all three runs point the same way and the ranges do not overlap.

Usage: uv run python studies/translation-quality-evaluation/same_day_spread.py
"""
from __future__ import annotations

import csv
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
MODEL = "claude-sonnet-5-5"
ROWS = [("운영 초안", "production-drafts-rerun"), ("운영 초안 + 규칙 기반 후처리", "production-drafts-rules"),
        ("제로샷 Claude", "claude-opus-5-5-zeroshot"), ("opus-mt", "opus-mt-tc-big-en-ko"),
        ("제로샷 Claude + 오류 추정과 고쳐 쓰기", "claude-opus-5-5-refine"),
        ("MADLAD-400-3B(2026-12-10 판정)", "madlad400-3b-mt")]


def load(name: str) -> dict[str, bool]:
    f = RESULTS / f"{name}-grades.{MODEL}.csv"
    if not f.exists():  # the CSV is written when a run ends; the jsonl under .work/grading/ fills as it goes
        return {}
    return {r["item_id"]: r["passed"] == "True" for r in csv.DictReader(f.open()) if r["parsed"] == "True"}


def main() -> None:
    rates = {}
    print("| 행 | " + " | ".join(f"{i}회 통과율" for i in (1, 2, 3)) + " | 세 번 판정이 같은 글 |")
    print("| --- | --- | --- | --- | --- |")
    for label, base in ROWS:
        runs = [load(f"{base}-same-r{i}") for i in (1, 2, 3)]
        if not all(runs):
            print(f"| {label} | " + " | ".join(f"{len(r)}건 채점" for r in runs) + " | 아직 끝나지 않은 행 |")
            continue
        rates[label] = [sum(r.values()) / len(r) for r in runs]
        common = set.intersection(*(set(r) for r in runs))
        same = sum(len({r[k] for r in runs}) == 1 for k in common)
        cells = " | ".join(f"{100 * x:.1f}%({sum(r.values())}/{len(r)})" for x, r in zip(rates[label], runs))
        print(f"| {label} | {cells} | {same}/{len(common)} |")
    labels = list(rates)
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            diffs = [y - x for x, y in zip(rates[a], rates[b])]
            same_dir = all(d > 0 for d in diffs) or all(d < 0 for d in diffs)
            apart = max(rates[a]) < min(rates[b]) or max(rates[b]) < min(rates[a])
            print(f"{a} 대 {b}: {'갈렸다' if same_dir and apart else '판정 변동 안의 차이'}")


if __name__ == "__main__":
    main()
