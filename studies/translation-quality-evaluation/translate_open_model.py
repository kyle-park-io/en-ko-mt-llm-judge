"""Translate the herald cases' English sources with an open MT model on this laptop, no API call.

Input (git-ignored): .work/herald-lineage/cases.jsonl
Output (git-ignored): .work/translations/<model short name>.jsonl (item_id, output, seconds)
Resumes: posts already in the jsonl are skipped.
Run: uv run python studies/translation-quality-evaluation/translate_open_model.py [--model M] [--limit N]
     --model google/madlad400-3b-mt uses the MADLAD adapter (translation_pipeline.madlad, 8-bit on the GPU).

The model is sentence-level (Marian, PLAN.md section 4), so each post is translated line by line.
URLs are taken out of a line before translation and put back at its end: the model was not
trained on them and rewrites them, while the rules-and-code layer needs them intact.
"""
import argparse
import json
import time
from pathlib import Path

from translation_pipeline.opus_mt import OpusMT
from translation_pipeline.rules import URL

here = Path(__file__).parent
work = here.parents[1] / ".work"
ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Helsinki-NLP/opus-mt-tc-big-en-ko")
ap.add_argument("--limit", type=int, default=0)
args = ap.parse_args()

out = work / "translations" / f"{args.model.split('/')[-1]}.jsonl"
out.parent.mkdir(parents=True, exist_ok=True)
done = {json.loads(l)["item_id"] for l in out.read_text().splitlines()} if out.exists() else set()
cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]
todo = [c for c in cases if c["item_id"] not in done][: args.limit or None]



if "madlad" in args.model:
    from translation_pipeline.madlad import Madlad
    mt = Madlad(args.model)
else:
    mt = OpusMT(args.model, work)
print(f"전체 {len(cases)}건, 이미 번역 {len(done)}건, 이번 {len(todo)}건, 장치 {mt.device}", flush=True)


with out.open("a") as f:
    for i, c in enumerate(todo, 1):
        started = time.monotonic()
        lines = c["source"].split("\n")
        texts, urls = [], []
        for line in lines:
            urls.append(URL.findall(line))
            texts.append(URL.sub("", line).strip())
        idx = [k for k, t in enumerate(texts) if any(ch.isalpha() for ch in t)]
        translated = dict(zip(idx, mt.translate_lines([texts[k] for k in idx])))
        result = []
        for k, line in enumerate(lines):
            body = translated.get(k, texts[k])
            result.append(" ".join(x for x in [body, *urls[k]] if x))
        rec = dict(item_id=c["item_id"], model=args.model, output="\n".join(result),
                   seconds=round(time.monotonic() - started, 2))
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        print(f"{i}/{len(todo)} {c['item_id']} {rec['seconds']}s", flush=True)
