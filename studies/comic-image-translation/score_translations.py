"""chrF and COMET of each engine's page translations against the official Korean lettering
(PLAN.md 5.2). No LLM call.

A page is one segment: the English lettering, the engine's Korean and the official Korean, each
joined with spaces in reading order. Translators split and merge bubbles, so item-level pairs do
not always line up; the page does. The reference is one translator's Korean, so a different good
translation scores lower (PLAN.md 5.2).

Input: results/translations/<engine>/<page>.json and the lettering in .work/comic/svg (fetch_pages.py)
Output: results/translation-scores.csv (per page and engine), results/translation-scores-summary.csv
Run: uv run python studies/comic-image-translation/score_translations.py [--no-comet]
COMET (Unbabel/wmt22-comet-da) took a peak RSS of 5.45 GiB in the text study on the desktop GPU,
so it is not run beside the Qwen runs (desktop request 2026-12-04).
"""
import argparse
import csv
import json
import statistics

from sacrebleu.metrics import CHRF

from page_cases import RESULTS, TRANSLATIONS, selected_pages

ap = argparse.ArgumentParser()
ap.add_argument("--no-comet", action="store_true")
ap.add_argument("--comet-batch", type=int, default=8)
args = ap.parse_args()

pages = {p.page: p for p in selected_pages()}
flat = lambda items: " ".join(" ".join(t.split()) for t in items)
outputs = {}
for d in sorted(x for x in TRANSLATIONS.iterdir() if x.is_dir()):
    outputs[d.name] = {f.stem: json.loads(f.read_text())["korean"] for f in sorted(d.glob("*.json"))
                       if f.stem in pages}

chrf = CHRF()
rows = []
for engine, out in outputs.items():
    for page, korean in out.items():
        p = pages[page]
        hyp, ref = flat(korean), flat(p.kr)
        rows.append(dict(episode=p.episode, page=page, engine=engine, n_items=len(korean),
                         chrf=round(chrf.sentence_score(hyp, [ref]).score, 2), comet=None))

if not args.no_comet:
    from comet import download_model, load_from_checkpoint
    import torch
    model = load_from_checkpoint(download_model("Unbabel/wmt22-comet-da"))
    data = [dict(src=flat(pages[r["page"]].en), mt=flat(outputs[r["engine"]][r["page"]]), ref=flat(pages[r["page"]].kr))
            for r in rows]
    pred = model.predict(data, batch_size=args.comet_batch, gpus=1 if torch.cuda.is_available() else 0,
                         progress_bar=False)
    for r, s in zip(rows, pred.scores):
        r["comet"] = round(s, 4)

with (RESULTS / "translation-scores.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

summary = []
for engine, out in outputs.items():
    rs = [r for r in rows if r["engine"] == engine]
    summary.append(dict(engine=engine, pages=len(rs),
                        chrf_corpus=round(chrf.corpus_score([flat(out[r["page"]]) for r in rs],
                                                            [[flat(pages[r["page"]].kr) for r in rs]]).score, 2),
                        comet_mean=round(statistics.mean(r["comet"] for r in rs), 4) if rs[0]["comet"] is not None else None))
with (RESULTS / "translation-scores-summary.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0]))
    w.writeheader()
    w.writerows(summary)
for s in summary:
    print(s)
