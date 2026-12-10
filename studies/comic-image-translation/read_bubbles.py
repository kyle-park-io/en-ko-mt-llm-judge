"""Experiment C (PLAN.md 5.1): read the English lettering of a page image, score CER against the SVG.

Engines: claude (claude -p with the page image, claude-sonnet-5-5), qwen (Qwen3-VL-4B in 4 bits
with the same prompt), florence2 (Florence-2-large, <OCR_WITH_REGION>, one item per text line)
and ppocr (PP-OCRv5 server, one item per text line, CPU). The open engines run on the desktop
(PLAN.md 8, open_models.py). OCR engines return lines rather than bubbles, so cer_unordered is
the fairer column for them; both are kept.

Writes results/bubble-reading.csv (page, engine, counts, CER, time; no text) and the raw
replies to .work/comic/outputs/reading/<engine>/<page>.txt (git-ignored). Pages already in
the CSV for that engine are skipped, so a stopped run resumes.

Usage: uv run python studies/comic-image-translation/read_bubbles.py --engine claude [--limit 20]
       desktop: ... read_bubbles.py --engine florence2|ppocr|qwen
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from page_cases import selected_rows
from translation_pipeline.claude_cli import ask
from translation_pipeline.comic_pages import bubbles
from translation_pipeline.text_metrics import cer, cer_unordered

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "comic"
OUT = HERE / "results" / "bubble-reading.csv"
FIELDS = ["episode", "page", "engine", "model", "n_truth", "n_read", "cer", "cer_unordered", "seconds", "cost_usd", "error"]
CLAUDE_MODEL = "claude-sonnet-5-5"
MODELS = {"claude": CLAUDE_MODEL, "qwen": "Qwen/Qwen3-VL-4B-Instruct",
          "florence2": "florence-community/Florence-2-large", "ppocr": "PP-OCRv5_server_det+rec"}
PROMPT = (
    "Open page.jpg, a comic page. Transcribe every piece of lettering on it: speech bubbles, captions "
    "and sound effects, in reading order. Keep each bubble or sound effect as one item. Reply with a JSON "
    "array of strings and nothing else."
)


def parse_items(reply: str) -> list[str]:
    m = re.search(r"\[.*\]", reply, re.S)
    if not m:
        raise ValueError("JSON 배열이 없는 답")
    items = json.loads(m.group(0))
    if not all(isinstance(x, str) for x in items):
        raise ValueError("문자열이 아닌 항목")
    return items


def rescore() -> None:
    """Recompute the scores of every row from the saved replies, after a change to the metric."""
    old = list(csv.DictReader(OUT.open()))
    for r in old:
        raw = WORK / "outputs" / "reading" / r["engine"] / f"{r['page']}.txt"
        if not raw.exists():
            continue
        truth = [b.text for b in bubbles((WORK / "svg" / r["episode"] / "en" / f"{r['page']}.svg").read_bytes())]
        try:
            items = parse_items(raw.read_text())
            r.update(n_read=len(items), cer=f"{cer(truth, items):.4f}",
                     cer_unordered=f"{cer_unordered(truth, items):.4f}", error="")
        except Exception as e:
            r["error"] = f"{type(e).__name__}: {str(e)[:150]}"
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in old)
    print(f"{len(old)}줄을 저장된 답으로 다시 채점했습니다")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=list(MODELS))
    ap.add_argument("--dtype", default="float16", help="Qwen3-VL, Florence-2 계산 자료형")
    ap.add_argument("--rescore", action="store_true", help="저장된 답으로 점수만 다시 계산")
    ap.add_argument("--limit", type=int, default=0, help="고른 쪽 가운데 앞에서부터 이만큼만(예비 시험)")
    args = ap.parse_args()
    if args.rescore:
        return rescore()
    if not args.engine:
        ap.error("--engine이 필요합니다")

    pages = selected_rows(args.limit)
    reader = None
    if args.engine != "claude":
        import open_models
        kwargs = {} if args.engine == "ppocr" else {"dtype": args.dtype}
        reader = open_models.get(args.engine, **kwargs)
    done = set()
    if OUT.exists():
        done = {(r["page"], r["engine"]) for r in csv.DictReader(OUT.open()) if not r["error"]}
    new_file = not OUT.exists()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for n, p in enumerate(pages, 1):
            if (p["page"], args.engine) in done:
                continue
            truth = [b.text for b in bubbles((WORK / "svg" / p["episode"] / "en" / f"{p['page']}.svg").read_bytes())]
            row = {"episode": p["episode"], "page": p["page"], "engine": args.engine, "model": MODELS[args.engine],
                   "n_truth": len(truth), "n_read": "", "cer": "", "cer_unordered": "", "seconds": "", "cost_usd": "", "error": ""}
            try:
                image = WORK / "img" / p["episode"] / f"{p['page']}.jpg"
                raw = WORK / "outputs" / "reading" / args.engine / f"{p['page']}.txt"
                raw.parent.mkdir(parents=True, exist_ok=True)
                if args.engine in ("florence2", "ppocr"):
                    items, seconds, text = reader.read(image)
                    raw.write_text(json.dumps(items, ensure_ascii=False))
                    row.update(seconds=f"{seconds:.1f}")
                else:
                    reply = (reader.ask(PROMPT, image=image) if reader
                             else ask(PROMPT, model=CLAUDE_MODEL, images={"page.jpg": image}))
                    raw.write_text(reply.text)
                    row.update(seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
                    items = parse_items(reply.text)
                row.update(n_read=len(items), cer=f"{cer(truth, items):.4f}",
                           cer_unordered=f"{cer_unordered(truth, items):.4f}")
            except Exception as e:  # the row keeps the reason; the run goes on to the next page
                row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
            w.writerow(row)
            f.flush()
            print(f"{n}/{len(pages)} {p['page']} CER {row['cer'] or '-'} {row['seconds']}초 {row['error']}", flush=True)


if __name__ == "__main__":
    main()
