"""Summarize results/production-drafts-grades.csv against whether a person edited the draft.

A person editing a draft is not the same as the draft having an MQM error (taste edits exist),
so this is a sanity check of the grader, not its agreement with human grading (PLAN.md 5.2).
Run: uv run python studies/translation-quality-evaluation/summarize_production_grades.py [model] [target]
(target: production-drafts, or an engine output name graded with --translations)
"""
import csv
import statistics
from math import comb
from pathlib import Path

import sys

model = sys.argv[1] if len(sys.argv) > 1 else "claude-sonnet-5-5"
target = sys.argv[2] if len(sys.argv) > 2 else "production-drafts"
rows = list(csv.DictReader((Path(__file__).parent / "results" / f"{target}-grades.{model}.csv").open()))
ok = [r for r in rows if r["parsed"] == "True"]
print(f"채점 {len(rows)}건, 해석된 답 {len(ok)}건")


def fisher_two_sided(a, b, c, d):
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    def p(x):
        return comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    obs = p(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    return sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9))


t = {(h, pz): 0 for h in ("edited", "accepted") for pz in ("True", "False")}
for r in ok:
    t[(r["human"], r["passed"])] += 1
for h in ("edited", "accepted"):
    n = t[(h, "True")] + t[(h, "False")]
    if n == 0:
        print(f"{h}: 채점한 글이 아직 없습니다")
        continue
    print(f"{h}: {n}건, 합격 {t[(h, 'True')]}건({t[(h, 'True')] / n:.1%}), 불합격 {t[(h, 'False')]}건")
p = fisher_two_sided(t[("edited", "False")], t[("edited", "True")], t[("accepted", "False")], t[("accepted", "True")])
print(f"Fisher 정확 검정(양측) p = {p:.4f}")
if ok:
    print(f"전체 통과율 {sum(r['passed'] == 'True' for r in ok) / len(ok):.1%}")
for sev in ("critical", "major", "minor"):
    print(sev, {h: sum(int(r[sev]) for r in ok if r["human"] == h) for h in ("edited", "accepted")})
secs = [float(r["seconds"]) for r in rows]
print(f"건당 시간 중앙값 {statistics.median(secs)}초, 가장 긴 값 {max(secs)}초, 시도 합 {sum(int(r['tries']) for r in rows)}회")
