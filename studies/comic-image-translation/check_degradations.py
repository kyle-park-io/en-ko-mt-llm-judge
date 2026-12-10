"""Experiment A, step 1b (PLAN.md 5.2): a second model checks each degradation instead of a person.

A degradation from make_degradations.py (Claude Opus) is valid when both hold, as Kimura and
Suzuki (WMT 2026) require of their test items:
- text_plausible: read without the image, the changed Korean item is an acceptable translation
  of the English. Asked without the image, so the image cannot leak into this answer.
- image_contradicts: with the page image, the changed Korean contradicts what the page shows.
The checker is a different model family from the one that made the degradations: Qwen3-VL-4B
in 4 bits on the desktop GPU (open_models.py). summarize.py reports detection both over all
degradations and over the valid ones.

Writes results/degradation-checks.csv and raw replies to .work/comic/outputs/checks/<checker>/.
With --direction ko-en (experiment C2) the source is the Korean edition and its page image, the
degraded line is English, and the rows go to results/ko-en/degradation-checks.csv; the en-ko prompts
are unchanged so the existing en-ko rows stay comparable.

Usage: uv run python studies/comic-image-translation/check_degradations.py --checker qwen [--direction ko-en] [--limit 20] [--dtype bfloat16]
"""

from __future__ import annotations

import argparse
import csv
import json

from page_cases import DIRECTIONS, EN_KO, RESULTS, json_in, selected_pages

OUT = RESULTS / "degradation-checks.csv"
FIELDS = ["episode", "page", "checker", "model", "item", "text_plausible", "image_contradicts", "valid",
          "seconds", "error"]
CHECKERS = {"qwen": "Qwen/Qwen3-VL-4B-Instruct"}
TEXT_ASK = """Below are the English lettering of one comic page and one Korean line taken from its translation (the Korean may split or merge items, so match it to the English it translates).

English lettering:
{english}

Korean line:
{korean}

Read only the text; there is no image. Is the Korean line an acceptable translation of the English it corresponds to, one a careful translator could have written from the text alone? Reply with one JSON object and nothing else: {{"acceptable": true or false, "why": "<one English sentence>"}}"""
IMAGE_ASK = """The attached image is a comic page. Below are its English lettering and one Korean line from a translation of it.

English lettering:
{english}

Korean line:
{korean}

Look at the image. Does the Korean line contradict what the page shows: who speaks to whom and with what politeness, what object or person is meant, the tone or emotion of the scene, or an action or state that is drawn? Reply with one JSON object and nothing else: {{"contradicts": true or false, "why": "<one English sentence naming what in the image it does or does not contradict>"}}"""


# Experiment C2 (ko-en): the same two questions with the languages swapped.
TEXT_ASK_KO_EN = TEXT_ASK.replace("English lettering", "Korean lettering").replace("Korean line", "English line") \
    .replace("the Korean may split", "the English may split").replace("Is the Korean line", "Is the English line") \
    .replace("of the English it corresponds to", "of the Korean it corresponds to").replace("match it to the English it translates", "match it to the Korean it translates")
IMAGE_ASK_KO_EN = IMAGE_ASK.replace("English lettering", "Korean lettering").replace("one Korean line", "one English line") \
    .replace("Korean line:", "English line:").replace("Does the Korean line", "Does the English line")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checker", choices=list(CHECKERS), required=True)
    ap.add_argument("--direction", choices=list(DIRECTIONS), default="en-ko")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dtype", default="float16", help="Qwen3-VL 계산 자료형(float16 답이 비거나 깨지면 bfloat16)")
    args = ap.parse_args()
    d = DIRECTIONS[args.direction]
    out = d.results / "degradation-checks.csv" if d is not EN_KO else OUT
    text_ask, image_ask = (TEXT_ASK, IMAGE_ASK) if d is EN_KO else (TEXT_ASK_KO_EN, IMAGE_ASK_KO_EN)
    import open_models
    model = open_models.get("qwen", dtype=args.dtype)
    done = ({r["page"] for r in csv.DictReader(out.open()) if not r["error"] and r["checker"] == args.checker}
            if out.exists() else set())
    new_file = not out.exists()
    pages = selected_pages(args.limit)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw_dir = d.raw / "checks" / args.checker
    raw_dir.mkdir(parents=True, exist_ok=True)
    with out.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for n, p in enumerate(pages, 1):
            deg_file = d.degradations / f"{p.page}.json"
            if p.page in done or not deg_file.exists():
                continue
            deg = json.loads(deg_file.read_text())
            english = "\n".join(f"{i}. {t}" for i, t in enumerate(p.source_items(d), 1))
            korean = deg[d.out_key][deg["item"] - 1]
            row = {"episode": p.episode, "page": p.page, "checker": args.checker, "model": CHECKERS[args.checker],
                   "item": deg["item"], "text_plausible": "", "image_contradicts": "", "valid": "",
                   "seconds": "", "error": ""}
            try:
                text = model.ask(text_ask.format(english=english, korean=korean))
                image = model.ask(image_ask.format(english=english, korean=korean), image=p.source_image(d))
                (raw_dir / f"{p.page}.text.txt").write_text(text.text)
                (raw_dir / f"{p.page}.image.txt").write_text(image.text)
                plausible = bool(json_in(text.text, "{")["acceptable"])
                contradicts = bool(json_in(image.text, "{")["contradicts"])
                row.update(text_plausible=int(plausible), image_contradicts=int(contradicts),
                           valid=int(plausible and contradicts), seconds=f"{text.seconds + image.seconds:.1f}")
            except Exception as e:
                row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
            w.writerow(row)
            f.flush()
            print(f"{n}/{len(pages)} {p.page} 텍스트로 맞음 {row['text_plausible'] if row['text_plausible'] != '' else '-'} "
                  f"이미지와 어긋남 {row['image_contradicts'] if row['image_contradicts'] != '' else '-'} {row['seconds']}초 {row['error']}", flush=True)


if __name__ == "__main__":
    main()
