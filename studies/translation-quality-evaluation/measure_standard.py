"""Count violations of the channel's term standard (rules/herald-standard.toml, decided 2026-12-03)
in the Claude draft, in the draft after the rules-and-code layer, and in what the person published.

Input (git-ignored): .work/herald-lineage/cases.jsonl, posted-urls.jsonl
Output: results/standard-violations.csv (per post and text: violations by standard item)
Run: uv run python studies/translation-quality-evaluation/measure_standard.py
"""
import collections
import csv
import json
from pathlib import Path

from translation_pipeline.rules import apply_layer, load_rules
from translation_pipeline.standard import CHECKS, violations

here = Path(__file__).parent
work = here.parents[1] / ".work" / "herald-lineage"
rules = load_rules(here / "rules" / "herald-standard.toml")
link_map = {}
for line in (work / "posted-urls.jsonl").read_text().splitlines():
    r = json.loads(line)
    if "0xMantleKR" in r["url"]:
        link_map.setdefault(r["item_id"].removeprefix("x:"), r["url"])

cases = [json.loads(l) for l in (work / "cases.jsonl").read_text().splitlines()]
rows, total = [], {k: collections.Counter() for k in ("draft", "draft_layer", "published")}
for c in cases:
    texts = {"draft": c["draft"], "draft_layer": apply_layer(c["draft"], link_map, rules)[0], "published": c["final"]}
    for name, text in texts.items():
        v = violations(text, link_map)
        total[name].update(v)
        total[name]["posts_with_any"] += any(v.values())
        rows.append(dict(item_id=c["item_id"], human=c["status"], text=name, **{k: v[k] for k in [*CHECKS, "4_link"]}))
with (here / "results" / "standard-violations.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for name in total:
    print(name, dict(total[name]))
