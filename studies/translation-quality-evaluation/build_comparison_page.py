"""Build one page that compares every system and grader in the main study: results/engine-comparison.html.

Requested 2026-12-08 ("전체가 잘 비교될 수 있도록 차트나 표"). The page reads only committed result
files, so it holds numbers and post ids, never post text (decision 0002):
  results/translation-scores-summary.csv       chrF, COMET, channel-standard violations per system and subset
  results/*-same-r{1,2,3}-grades.*.csv         MQM verdicts of three grading runs on 2026-12-08 (same-day-spread.md);
                                               runs on different days moved the pass rate by up to 32 points, so bars
                                               use these and the earlier single run is kept only as a table column
  results/*-grades.claude-sonnet-5-5.csv       the earlier single run per engine
  results/agent-pregrade-agreement.csv         the blind second model against the LLM grader (60-post sample)
  results/human-grading-items.csv              the requester's blind grades per post, once they exist
Subsets: all 133 posts, the 41 with a reviewer decision (25 alignment rewrites approved, 16 rewritten by the
reviewer), the 92 without a review record (production-drafts-grading.md, correction of 2026-12-07).
Writes results/human-vs-same-day-judge.csv: the human verdicts against each same-day run.
Run: uv run python studies/translation-quality-evaluation/build_comparison_page.py
Re-run after `human_grading.py score --reviewed` to add the human agreement.
"""
import csv
import json
import math
from datetime import date
from pathlib import Path

here = Path(__file__).parent
res = here / "results"

# system id in translation-scores-summary.csv (None: chrF and COMET not measured) -> engine key, rules layer,
# grades of three runs on 2026-12-08 (results/<base>-same-r{1,2,3}-...), earlier single grading run and its date
SYSTEMS = [
    ("claude-production-draft", "production", False, "production-drafts-rerun-same", "production-drafts", "2026-12-03"),
    ("claude-production-draft+layer", "production", True, "production-drafts-rules-same", "production-drafts-rules", "2026-12-07"),
    ("claude-opus-5-5-zeroshot", "zeroshot", False, "claude-opus-5-5-zeroshot-same", "claude-opus-5-5-zeroshot", "2026-12-06"),
    ("claude-opus-5-5-zeroshot+layer", "zeroshot", True, None, None, None),
    ("opus-mt-tc-big-en-ko", "opusmt", False, "opus-mt-tc-big-en-ko-same", "opus-mt-tc-big-en-ko", "2026-12-03"),
    ("opus-mt-tc-big-en-ko+layer", "opusmt", True, None, None, None),
    (None, "refine", False, "claude-opus-5-5-refine-same", None, None),
]
SUBSETS = ("all", "edited", "accepted")  # grades CSV `human` column: edited = 41 reviewed posts, accepted = 92 without a review record
MODEL = "claude-sonnet-5-5"


def grades(base):
    """item_id -> (passed, critical) for parsed rows of one grading run."""
    f = res / f"{base}-grades.{MODEL}.csv"
    return {r["item_id"]: (r["passed"] == "True", int(r["critical"])) for r in csv.DictReader(open(f)) if r["parsed"] == "True"}


def wilson(k, n):
    if n == 0:
        return None
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(c - h, 4), round(c + h, 4)]


def kappa(pairs):
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


summary = {(r["system"], r["posts"]): r for r in csv.DictReader(open(res / "translation-scores-summary.csv"))}
status = {r["item_id"]: r["human"] for r in csv.DictReader(open(res / f"production-drafts-grades.{MODEL}.csv"))}
in_subset = lambda item, subset: subset == "all" or status[item] == subset
rows = []
for sid, engine, layer, same, earlier, earlier_date in SYSTEMS:
    runs = [grades(f"{same}-r{i}") for i in (1, 2, 3)] if same else []
    first = grades(earlier) if earlier else {}
    for subset in SUBSETS:
        s = summary.get((sid, subset))
        n = sum(in_subset(i, subset) for i in status)
        row = {"system": sid or "claude-opus-5-5-refine", "engine": engine, "layer": layer, "subset": subset, "posts": n,
               "chrf": float(s["chrf_corpus"]) if s else None, "comet": float(s["comet_mean"]) if s else None,
               "violating": int(s["posts_with_violation"]) if s else None,
               "pass_rate": None, "ci": None, "runs": None, "same_all": None, "critical": None, "earlier": None}
        if runs:
            per = []
            for g in runs:
                gs = {k: v for k, v in g.items() if in_subset(k, subset)}
                k = sum(p for p, _ in gs.values())
                per.append({"passed": k, "graded": len(gs), "rate": round(k / len(gs), 4), "critical": sum(c for _, c in gs.values())})
            common = [k for k in set.intersection(*(set(g) for g in runs)) if in_subset(k, subset)]
            row.update(runs=per, pass_rate=round(sum(p["rate"] for p in per) / 3, 4),
                       ci=[min(p["rate"] for p in per), max(p["rate"] for p in per)],
                       same_all=[sum(len({g[k][0] for g in runs}) == 1 for k in common), len(common)],
                       critical=[p["critical"] for p in per])
        if first:
            gs = {k: v for k, v in first.items() if in_subset(k, subset)}
            k = sum(p for p, _ in gs.values())
            row["earlier"] = {"date": earlier_date, "passed": k, "graded": len(gs), "rate": round(k / len(gs), 4)}
        rows.append(row)

ENGINE_OF = {"production-drafts": "production", "opus-mt-tc-big-en-ko": "opusmt", "all": "all"}
agreement = []
for r in csv.DictReader(open(res / "agent-pregrade-agreement.csv")):
    agreement.append({"judge": "pregrade", "engine": ENGINE_OF[r["engine"]], "subset": "all", "n": int(r["graded"]),
                      "agree": int(r["agree"]), "rate": float(r["agreement"]),
                      "ci": [float(x) for x in r["ci95"].split("-")], "kappa": float(r["kappa"]) if r["kappa"] else None,
                      "judge_pass": int(r["sheet_pass"]), "llm_pass": int(r["llm_pass"]),
                      "p_pos": None, "p_neg": None, "judge_only_fail": None, "llm_only_fail": None})
def agree(ps):
    """Agreement of (other verdict, LLM verdict) pairs, with positive and negative specific agreement
    (Cicchetti and Feinstein 1990) because kappa drops apart from agreement when one verdict dominates."""
    a = sum(x == y for x, y in ps)
    both_pass, both_fail = sum(x and y for x, y in ps), sum((not x) and (not y) for x, y in ps)
    off = len(ps) - both_pass - both_fail
    return {"n": len(ps), "agree": a, "rate": round(a / len(ps), 4), "ci": wilson(a, len(ps)), "kappa": kappa(ps),
            "p_pos": round(2 * both_pass / (2 * both_pass + off), 3) if 2 * both_pass + off else None,
            "p_neg": round(2 * both_fail / (2 * both_fail + off), 3) if 2 * both_fail + off else None,
            "judge_only_fail": sum((not x) and y for x, y in ps), "llm_only_fail": sum(x and not y for x, y in ps),
            "judge_pass": sum(x for x, _ in ps), "llm_pass": sum(y for _, y in ps)}


SAME_COLS = ["n", "agree", "rate", "kappa", "p_pos", "p_neg", "llm_only_fail", "judge_only_fail", "judge_pass", "llm_pass"]
same_day = {(e, i): grades(f"{b}-r{i}") for e, b in (("production", "production-drafts-rerun-same"),
                                                        ("opusmt", "opus-mt-tc-big-en-ko-same")) for i in (1, 2, 3)}
same_rows = []
human_file = res / "human-grading-items.csv"
human_n = 0
if human_file.exists():
    items = list(csv.DictReader(open(human_file)))
    human_n = len(items)
    for subset in SUBSETS:
        for engine in ("production", "opusmt", "all"):
            ps = [(i["human_pass"] == "True", i["llm_pass"] == "True") for i in items
                  if (engine == "all" or ENGINE_OF[i["engine"]] == engine) and in_subset(i["item_id"], subset)]
            if not ps:
                continue
            agreement.append({"judge": "human", "engine": engine, "subset": subset, **agree(ps)})
            # the same human verdicts against the three same-day runs of the LLM grader (2026-12-08)
            per = []
            for i in (1, 2, 3):
                ps = [(it["human_pass"] == "True", same_day[(ENGINE_OF[it["engine"]], i)][it["item_id"]][0]) for it in items
                      if (engine == "all" or ENGINE_OF[it["engine"]] == engine) and in_subset(it["item_id"], subset)
                      and it["item_id"] in same_day[(ENGINE_OF[it["engine"]], i)]]
                per.append({"run": i, **agree(ps)})
                same_rows.append({"engine": engine, "subset": subset, "run": i, **{k: per[-1][k] for k in SAME_COLS}})
            row = {"judge": "human_same", "engine": engine, "subset": subset, "runs": per,
                   "n": per[0]["n"], "agree": [p["agree"] for p in per], "range": {}}
            for key in ("rate", "kappa", "p_pos", "p_neg"):
                vals = [p[key] for p in per]
                row[key] = None if None in vals else round(sum(vals) / 3, 4)
                row["range"][key] = None if None in vals else [min(vals), max(vals)]
            agreement.append(row)
    with open(res / "human-vs-same-day-judge.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["engine", "subset", "run", *SAME_COLS])
        w.writeheader()
        w.writerows(same_rows)

data = {"built": date.today().isoformat(), "rows": rows, "agreement": agreement, "human_items": human_n}
page = (here / "comparison_page.html").read_text().replace("/*DATA*/{}", json.dumps(data, ensure_ascii=False))
out = res / "engine-comparison.html"
out.write_text(page)
print(f"{out}: {len(rows)} system rows, {len(agreement)} agreement rows, human-graded posts {human_n}")
