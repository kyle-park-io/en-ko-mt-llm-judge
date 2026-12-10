"""How much the instruction-only Claude baseline moves when the same 133 posts are translated three
times (PLAN.md section 5: `claude -p` runs each case three times and reports the spread).

Per run: corpus chrF (as in translation-scores-summary.csv) against the same reference as score_translations.py (the published
text with the rules layer), posts that break the channel standard, with and without the layer.
Across runs: how many posts came out word for word the same in all three runs, and the chrF of
each run against another (how far two runs of the same input drift apart). COMET is left out so
the script runs without a GPU; score_translations.py gives COMET for run 1.

Input (git-ignored): .work/herald-lineage/cases.jsonl, posted-urls.jsonl,
  .work/translations/claude-opus-5-5-zeroshot.jsonl (run 1), .work/translations/repeats/*-r2.jsonl, *-r3.jsonl
Output: results/repeat-spread.csv
Run: uv run python studies/translation-quality-evaluation/repeat_spread.py
"""
import csv
import itertools
import json
import statistics
from pathlib import Path

from sacrebleu.metrics import CHRF

from translation_pipeline.rules import apply_layer, load_rules
from translation_pipeline.standard import violations

here = Path(__file__).parent
work = here.parents[1] / ".work"
MODEL = "claude-opus-5-5"

rules = load_rules(here / "rules" / "herald-standard.toml")
link_map = {}
for line in (work / "herald-lineage" / "posted-urls.jsonl").read_text().splitlines():
    r = json.loads(line)
    if "0xMantleKR" in r["url"]:
        link_map.setdefault(r["item_id"].removeprefix("x:"), r["url"])
cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]
layer = lambda t: apply_layer(t, link_map, rules)[0]
ref = {c["item_id"]: layer(c["final"]) for c in cases}

paths = {1: work / "translations" / f"{MODEL}-zeroshot.jsonl",
         2: work / "translations" / "repeats" / f"{MODEL}-zeroshot-r2.jsonl",
         3: work / "translations" / "repeats" / f"{MODEL}-zeroshot-r3.jsonl"}
runs = {n: {r["item_id"]: r["output"] for r in map(json.loads, p.read_text().splitlines())} for n, p in paths.items()}
ids = sorted(set.intersection(*(set(o) for o in runs.values())) & set(ref))

chrf = CHRF()
rows = []
for n, out in runs.items():
    for layered in (False, True):
        hyp = {k: layer(out[k]) if layered else out[k] for k in ids}
        rows.append(dict(run=n, layer=layered, posts=len(ids),
                         chrf_corpus=round(chrf.corpus_score([hyp[k] for k in ids], [[ref[k] for k in ids]]).score, 2),
                         violating_posts=sum(sum(violations(hyp[k], link_map).values()) > 0 for k in ids)))

same = sum(len({runs[n][k] for n in runs}) == 1 for k in ids)
pairs = {f"r{a}-r{b}": round(chrf.corpus_score([runs[a][k] for k in ids], [[runs[b][k] for k in ids]]).score, 2)
         for a, b in itertools.combinations(sorted(runs), 2)}

with (here / "results" / "repeat-spread.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

for r in rows:
    print(r)
print(f"identical in all three runs: {same}/{len(ids)}")
print("run-to-run chrF:", pairs)
for layered in (False, True):
    vals = [r["chrf_corpus"] for r in rows if r["layer"] == layered]
    viol = [r["violating_posts"] for r in rows if r["layer"] == layered]
    print(f"layer={layered}: chrF {min(vals)}..{max(vals)} (sd {statistics.stdev(vals):.2f}), violating posts {min(viol)}..{max(viol)}")
