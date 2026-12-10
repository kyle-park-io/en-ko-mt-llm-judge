"""Measure the rules-and-code layer on herald drafts (PLAN.md 5.2, 2nd stage).

Input (git-ignored): .work/herald-lineage/cases.jsonl, posted-urls.jsonl
Rules: rules/herald-rules.toml (learned from edited posts #1 to #20 only)
Output: results/rules-layer.csv (per post: split, edit hunks before and after, rules fired)
        results/rules-layer-by-rule.csv (each part applied alone: firings that moved the draft
        closer to the human final, further from it, or neither, per split)
Run: uv run python studies/translation-quality-evaluation/measure_rules_layer.py
"""
import collections
import csv
import difflib
import json
import re
from pathlib import Path

from translation_pipeline.rules import apply_layer, apply_link_map, apply_rule, load_rules

here = Path(__file__).parent
work = here.parents[1] / ".work" / "herald-lineage"
rules = load_rules(here / "rules" / "herald-rules.toml")
link_map = {}
for line in (work / "posted-urls.jsonl").read_text().splitlines():
    r = json.loads(line)
    if "0xMantleKR" in r["url"]:
        link_map.setdefault(r["item_id"].removeprefix("x:"), r["url"])

pairs = json.loads((work / "pairs.json").read_text())
edited_no = {p["item_id"]: i for i, p in enumerate(pairs)}  # number used in herald-edits.csv
cases = [json.loads(l) for l in (work / "cases.jsonl").read_text().splitlines()]


def hunks(a: str, b: str) -> int:
    ta, tb = re.findall(r"\S+|\s+", a), re.findall(r"\S+|\s+", b)
    return sum(op != "equal" for op, *_ in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes())


rows, summary = [], collections.defaultdict(collections.Counter)
for c in cases:
    no = edited_no.get(c["item_id"])
    split = "accepted" if c["status"] == "accepted" else ("learn" if no <= 20 else "test")
    out, fired = apply_layer(c["draft"], link_map, rules)
    before, after = hunks(c["draft"], c["final"]), hunks(out, c["final"])
    s = summary[split]
    s["posts"] += 1
    s["hunks_before"] += before
    s["hunks_after"] += after
    s["changed"] += out != c["draft"]
    s["better"] += after < before
    s["worse"] += after > before
    rows.append(dict(item_id=c["item_id"], number="" if no is None else no, split=split,
                     hunks_before=before, hunks_after=after, fired="; ".join(fired)))

out_csv = here / "results" / "rules-layer.csv"
with out_csv.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("대응표 글 수:", len(link_map), "규칙 수:", len(rules))
for split in ("learn", "test", "accepted"):
    print(split, dict(summary[split]))


# Each part alone: does one firing move the draft closer to what the person published?
by_rule = []
parts = [("link", "link map from the production DB", lambda t: apply_link_map(t, link_map))]
parts += [(f"{r.kind}:{r.pattern}", r.learned_from, (lambda r: lambda t: apply_rule(t, r))(r)) for r in rules]
for name, learned, fn in parts:
    t = collections.Counter()
    for c in cases:
        out = fn(c["draft"])
        if out == c["draft"]:
            continue
        no = edited_no.get(c["item_id"])
        split = "accepted" if no is None else ("learn" if no <= 20 else "test")
        d = hunks(out, c["final"]) - hunks(c["draft"], c["final"])
        t[f"{split}_{'closer' if d < 0 else 'further' if d > 0 else 'same'}"] += 1
    closer = sum(v for k, v in t.items() if k.endswith("closer"))
    by_rule.append(dict(part=name, learned_from=learned, firings=sum(t.values()), closer=closer,
                        **{f"{sp}_{o}": t[f"{sp}_{o}"] for sp in ("learn", "test", "accepted")
                           for o in ("closer", "further", "same")}))
with (here / "results" / "rules-layer-by-rule.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(by_rule[0]))
    w.writeheader()
    w.writerows(by_rule)
for r in by_rule:
    print(f"{r['part'][:40]:40} 발동 {r['firings']:3} 가까워짐 {r['closer']:3}")
