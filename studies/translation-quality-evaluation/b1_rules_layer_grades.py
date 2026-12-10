"""Does the rules-and-code layer change the MQM pass rate of the production drafts (question B1)?

Pre-stated before running (2026-12-07, rules_layer_outputs.py): the layer only rewrites links,
glossary terms and fixed channel phrases, so the pass rate with the layer stays near the drafts'
79.7% (106/133). If it falls clearly below, the line "keep the layer whatever the engine" changes.

The first grading of the layered drafts (2026-12-07) passed 88/133, but 8 of the 81 posts the layer
left unchanged also flipped from pass to fail against the 2026-12-03 grades, so the same judge on the
same text moved between days. This script therefore pairs the layered drafts with the drafts graded
again on the same day (production-drafts-rerun) and splits the posts the layer changed from those it
left alone. For posts that flipped, it reports whether a major or critical error span touches text
the layer rewrote.

Inputs (git-ignored): .work/herald-lineage/cases.jsonl, .work/translations/production-drafts-rules.jsonl,
.work/grading/production-drafts-{rules,rerun}.claude-sonnet-5-5.jsonl
Inputs (committed): results/production-drafts-grades.claude-sonnet-5-5.csv (2026-12-03),
results/production-drafts-{rules,rerun}-grades.claude-sonnet-5-5.csv
Output: results/b1-rules-layer-grades.csv (one row per comparison). No model calls.

Usage: uv run python studies/translation-quality-evaluation/b1_rules_layer_grades.py
"""
import csv
import difflib
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / ".work"
RES = HERE / "results"
MODEL = "claude-sonnet-5-5"


def grades(name):
    path = RES / (f"{name}-grades.{MODEL}.csv" if name != "production-drafts" else f"production-drafts-grades.{MODEL}.csv")
    return {r["item_id"]: r["passed"] == "True" for r in csv.DictReader(open(path, encoding="utf-8"))}


def mcnemar(b, c):
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n)


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return mid - half, mid + half


def changed_spans(a, b):
    """Character ranges of b that the layer inserted or replaced."""
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return [(j1, j2) for tag, _, _, j1, j2 in sm.get_opcodes() if tag in ("replace", "insert")]


def main():
    cases = {json.loads(l)["item_id"]: json.loads(l) for l in open(WORK / "herald-lineage/cases.jsonl", encoding="utf-8")}
    layered = {json.loads(l)["item_id"]: json.loads(l)["output"] for l in open(WORK / "translations/production-drafts-rules.jsonl", encoding="utf-8")}
    errors = {}
    for line in open(WORK / f"grading/production-drafts-rules.{MODEL}.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("parsed"):
            errors[r["item_id"]] = r.get("errors") or []
    first, rerun, rules = grades("production-drafts"), grades("production-drafts-rerun"), grades("production-drafts-rules")
    ids = sorted(set(first) & set(rerun) & set(rules) & set(layered))
    same = [i for i in ids if layered[i] == cases[i]["draft"]]
    diff = [i for i in ids if layered[i] != cases[i]["draft"]]
    rows = []
    for label, a, b, a_name, b_name in [
        ("초안 12-03 대 초안 12-07", first, rerun, "drafts-12-03", "drafts-12-07"),
        ("초안 12-07 대 규칙 기반 후처리 12-07", rerun, rules, "drafts-12-07", "rules-12-07"),
    ]:
        for subset_name, subset in [("전체", ids), ("규칙 기반 후처리가 바꾸지 않은 글", same), ("규칙 기반 후처리가 바꾼 글", diff)]:
            ka, kb = sum(a[i] for i in subset), sum(b[i] for i in subset)
            only_a = sum(a[i] and not b[i] for i in subset)
            only_b = sum(b[i] and not a[i] for i in subset)
            la, ha = wilson(ka, len(subset))
            lb, hb = wilson(kb, len(subset))
            rows.append({"comparison": label, "subset": subset_name, "items": len(subset),
                         "a": a_name, "b": b_name, "pass_a": ka, "ci_a": f"{la:.3f}-{ha:.3f}",
                         "pass_b": kb, "ci_b": f"{lb:.3f}-{hb:.3f}",
                         "pass_only_a": only_a, "pass_only_b": only_b,
                         "agreement": f"{(len(subset) - only_a - only_b) / len(subset):.3f}",
                         "mcnemar_p": f"{mcnemar(only_a, only_b):.4f}"})
    flips = [i for i in diff if rerun[i] and not rules[i]]
    touched = 0
    for i in flips:
        out = layered[i]
        spans = changed_spans(cases[i]["draft"], out)
        hit = False
        for e in errors.get(i, []):
            if str(e.get("severity", "")).lower() not in ("major", "critical"):
                continue
            s = str(e.get("span") or "")
            pos = out.find(s) if s else -1
            if pos >= 0 and any(pos < j2 and j1 < pos + len(s) for j1, j2 in spans):
                hit = True
        touched += hit
        print(f"{i} 주요 오류가 규칙 기반 후처리가 고친 글자에 걸림: {'예' if hit else '아니오'}")
    out_path = RES / "b1-rules-layer-grades.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print(f"규칙 기반 후처리가 바꾼 글에서 12-07 초안 합격, 규칙 기반 후처리 불합격: {len(flips)}건, 그 가운데 주요 오류가 고친 글자에 걸린 글 {touched}건")
    print("썼습니다:", out_path)


if __name__ == "__main__":
    main()
