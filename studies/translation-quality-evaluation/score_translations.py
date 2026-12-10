"""Score each engine's output on the herald cases with code metrics: chrF, COMET and the
channel's term standard. No LLM call.

Systems: the production Claude draft and each open-model output in .work/translations/, each
with and without the rules-and-code layer.
Reference: what the person published, with the layer applied (PLAN.md section 5.2): the published
text still breaks the channel standard 42 times, and a raw reference would mark down outputs that
follow it. For the 92 accepted posts the published text is the Claude draft itself, so the Claude
draft's scores are an upper bound and not a fair comparison; the 41 edited posts are reported apart.

Input (git-ignored): .work/herald-lineage/cases.jsonl, posted-urls.jsonl, .work/translations/*.jsonl
Output: results/translation-scores.csv (per post and system), results/translation-scores-summary.csv
Run: uv run python studies/translation-quality-evaluation/score_translations.py [--no-comet]
"""
import argparse
import csv
import json
import statistics
from pathlib import Path

from sacrebleu.metrics import CHRF

from translation_pipeline.rules import apply_layer, load_rules
from translation_pipeline.standard import NAMES, violations

here = Path(__file__).parent
work = here.parents[1] / ".work"
ap = argparse.ArgumentParser()
ap.add_argument("--no-comet", action="store_true")
ap.add_argument("--comet-batch", type=int, default=8)
args = ap.parse_args()

rules = load_rules(here / "rules" / "herald-standard.toml")
link_map = {}
for line in (work / "herald-lineage" / "posted-urls.jsonl").read_text().splitlines():
    r = json.loads(line)
    if "0xMantleKR" in r["url"]:
        link_map.setdefault(r["item_id"].removeprefix("x:"), r["url"])
cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]

outputs = {"claude-production-draft": {c["item_id"]: c["draft"] for c in cases}}
for f in sorted((work / "translations").glob("*.jsonl")):
    outputs[f.stem] = {r["item_id"]: r["output"] for r in map(json.loads, f.read_text().splitlines())}

layer = lambda t: apply_layer(t, link_map, rules)[0]
systems = {}
for name, out in outputs.items():
    systems[name] = out
    systems[name + "+layer"] = {k: layer(v) for k, v in out.items()}
ref = {c["item_id"]: layer(c["final"]) for c in cases}
status = {c["item_id"]: c["status"] for c in cases}
src = {c["item_id"]: c["source"] for c in cases}

chrf = CHRF()
rows = []
for name, out in systems.items():
    for k, hyp in out.items():
        v = violations(hyp, link_map)
        rows.append(dict(item_id=k, human=status[k], system=name,
                         chrf=round(chrf.sentence_score(hyp, [ref[k]]).score, 2), comet=None,
                         standard_violations=sum(v.values()), **{n: v[n] for n in NAMES}))

if not args.no_comet:
    from comet import download_model, load_from_checkpoint
    import torch
    model = load_from_checkpoint(download_model("Unbabel/wmt22-comet-da"))
    flat = lambda t: " ".join(t.split())
    data = [dict(src=flat(src[r["item_id"]]), mt=flat(systems[r["system"]][r["item_id"]]), ref=flat(ref[r["item_id"]]))
            for r in rows]
    pred = model.predict(data, batch_size=args.comet_batch, gpus=1 if torch.cuda.is_available() else 0, progress_bar=False)
    for r, s in zip(rows, pred.scores):
        r["comet"] = round(s, 4)

with (here / "results" / "translation-scores.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

summary = []
for name in systems:
    for group in ("all", "edited", "accepted"):
        rs = [r for r in rows if r["system"] == name and (group == "all" or r["human"] == group)]
        if not rs:
            continue
        summary.append(dict(system=name, posts=group, n=len(rs),
                            chrf_corpus=round(chrf.corpus_score([systems[name][r["item_id"]] for r in rs],
                                                                [[ref[r["item_id"]] for r in rs]]).score, 2),
                            comet_mean=round(statistics.mean(r["comet"] for r in rs), 4) if rs[0]["comet"] is not None else None,
                            posts_with_violation=sum(r["standard_violations"] > 0 for r in rs)))
with (here / "results" / "translation-scores-summary.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0]))
    w.writeheader()
    w.writerows(summary)
for s in summary:
    print(s)
