"""Did the LLM judge pass the drafts whose human edits were about fluency and style?

Pre-stated before running (2026-12-07): if the judge does not see fluency and style
edits, drafts edited only for fluency or style pass at about the rate of unedited
drafts (82.6%), and above drafts edited only for terminology, locale or accuracy.
Groups come from the first annotator's categories in results/herald-edits.csv; the
judge results are results/production-drafts-grades.claude-sonnet-5-5.csv. No model calls.

Usage: python3 style_edit_signal.py  (writes results/style-edit-signal.csv)
"""
import csv
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
STYLE = ("유창성", "문체")


def fisher_two_sided(a, b, c, d):
    """Fisher's exact test for [[a, b], [c, d]], two-sided by summing tables no likelier."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    def p(x):
        return comb(r1, x) * comb(r2, c1 - x) / comb(n, c1)
    p0 = p(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= p0 * (1 + 1e-9)))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    ph = k / n
    den = 1 + z * z / n
    mid = (ph + z * z / (2 * n)) / den
    half = z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** 0.5) / den
    return (mid - half, mid + half)


def main():
    grades = {r["item_id"]: r for r in csv.DictReader(open(HERE / "results/production-drafts-grades.claude-sonnet-5-5.csv", encoding="utf-8"))}
    edits = list(csv.DictReader(open(HERE / "results/herald-edits.csv", encoding="utf-8")))
    groups = {"말투만 고친 글": [], "말투와 다른 갈래를 함께 고친 글": [], "말투 없이 고친 글": []}
    missing = []
    for e in edits:
        item = "x:" + e["원문 링크"].rstrip("/").rsplit("/", 1)[-1]
        g = grades.get(item)
        if g is None or g["human"] != "edited":
            missing.append(e["번호"])
            continue
        cats = [c.strip() for c in e["오류 갈래"].split(";")]
        style = [c for c in cats if c.startswith(STYLE)]
        key = "말투만 고친 글" if style and len(style) == len(cats) else ("말투와 다른 갈래를 함께 고친 글" if style else "말투 없이 고친 글")
        groups[key].append(g)
    unedited = [g for g in grades.values() if g["human"] == "accepted"]
    rows = []
    for name, gs in [("그대로 낸 글", unedited)] + list(groups.items()):
        k = sum(g["passed"] == "True" for g in gs)
        minor = sum(int(g["minor"]) > 0 for g in gs)
        lo, hi = wilson(k, len(gs))
        rows.append({"group": name, "items": len(gs), "llm_pass": k, "llm_pass_rate": f"{k/len(gs):.3f}" if gs else "",
                     "ci95": f"{lo:.3f}-{hi:.3f}", "with_minor": minor})
    out = HERE / "results/style-edit-signal.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    only, none = groups["말투만 고친 글"], groups["말투 없이 고친 글"]
    a = sum(g["passed"] == "True" for g in only); b = len(only) - a
    c = sum(g["passed"] == "True" for g in none); d = len(none) - c
    print(f"Fisher 말투만 vs 말투 없이: [[{a},{b}],[{c},{d}]] p = {fisher_two_sided(a, b, c, d):.4f}")
    u = sum(g["passed"] == "True" for g in unedited)
    print(f"Fisher 말투만 vs 그대로 낸 글: [[{a},{b}],[{u},{len(unedited)-u}]] p = {fisher_two_sided(a, b, u, len(unedited)-u):.4f}")
    print("빠진 번호:", missing)


if __name__ == "__main__":
    main()
