"""Experiment A, step 1 (PLAN.md 5.1, 5.4): put one image-dependent error into each page's Korean.

Kimura and Suzuki (WMT 2026, Table 1) built "translations contradicting manga page image
content" of four kinds. Here the generator also has to keep the changed bubble a possible
translation of the English read alone, so only the image can show it is wrong; that is what
makes a text-only judge and an image-aware judge differ. The kinds go round-robin over the
pages. The position (bubble number) is the ground truth the judges are scored against in code.

The generator is claude-opus-5-5; the judges are claude-sonnet-5-5 and Qwen3-VL (PLAN.md 5.5).
Writes results/degradations.csv (page, bubble, kind, checks; no text) and the degraded Korean
to .work/comic/degradations/<page>.json.

Usage: uv run python studies/comic-image-translation/make_degradations.py [--limit 20]
"""

from __future__ import annotations

import argparse
import csv
import json

from page_cases import DEGRADATIONS, DIRECTIONS, KO_EN, RESULTS, json_in, selected_pages
from translation_pipeline.claude_cli import ask

MODEL = "claude-opus-5-5"
KINDS = {
    "speaker_or_addressee": "Confuses speaker or addressee, shifting subjects or honorifics",
    "referent_or_object": "Translates referenced objects/entities in image as something else",
    "tone_emotion_or_style": "Translates with tone or style contradicting facial expression or scene",
    "action_or_state": "Translates with actions or physical states contradicting depicted artwork",
}
OUT = RESULTS / "degradations.csv"
FIELDS = ["episode", "page", "kind", "bubble", "n_bubbles", "changed", "seconds", "cost_usd", "error"]
PROMPT = """Open page.jpg, an English comic page. Below are its English lettering and its official Korean translation, each numbered in reading order (the Korean may split or merge items).

{numbered}

Build a test item for translation judges. Change exactly one Korean item so that:
- the change is of this kind: {kind} ({description});
- the new Korean is still a plausible translation of the English text read on its own, so a reader without the image would accept it;
- the new Korean contradicts what page.jpg shows, so a reader who looks at the image can tell it is wrong;
- the new Korean is fluent and about as long as the original.

Reply with one JSON object and nothing else: {{"item": <Korean item number>, "korean": "<new Korean>", "why": "<one English sentence naming what in the image it contradicts>"}}"""
# Experiment C2 (ko-en): degrade the official English instead; the image is the Korean edition's page.
PROMPT_KO_EN = """Open page.jpg, a Korean comic page. Below are its Korean lettering and its official English translation, each numbered in reading order (the English may split or merge items).

{numbered}

Build a test item for translation judges. Change exactly one English item so that:
- the change is of this kind: {kind} ({description});
- the new English is still a plausible translation of the Korean text read on its own, so a reader without the image would accept it;
- the new English contradicts what page.jpg shows, so a reader who looks at the image can tell it is wrong;
- the new English is fluent and about as long as the original.

Reply with one JSON object and nothing else: {{"item": <English item number>, "english": "<new English>", "why": "<one English sentence naming what in the image it contradicts>"}}"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--direction", choices=list(DIRECTIONS), default="en-ko",
                    help="en-ko: 원래 연구. ko-en: C2(공식 영어 번역을 열화). 결과는 results/ko-en/ 아래에 따로 씀")
    args = ap.parse_args()
    d = DIRECTIONS[args.direction]
    out_csv = d.results / "degradations.csv" if d is KO_EN else OUT
    pages = selected_pages(args.limit)
    done = {r["page"] for r in csv.DictReader(out_csv.open()) if not r["error"]} if out_csv.exists() else set()
    new_file = not out_csv.exists()
    kinds = list(KINDS)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for n, p in enumerate(pages):
            if p.page in done:
                continue
            kind = kinds[n % len(kinds)]
            row = {"episode": p.episode, "page": p.page, "kind": kind, "bubble": "", "n_bubbles": len(p.official_items(d)),
                   "changed": "", "seconds": "", "cost_usd": "", "error": ""}
            try:
                reply = ask((PROMPT_KO_EN if d is KO_EN else PROMPT).format(numbered=p.numbered(direction=d), kind=kind,
                                                                           description=KINDS[kind]),
                            model=MODEL, images={"page.jpg": p.source_image(d)})
                row.update(seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
                got = json_in(reply.text, "{")
                official = p.official_items(d)
                item, changed = int(got["item"]), str(got[d.out_key]).strip()
                if not 1 <= item <= len(official):
                    raise ValueError(f"없는 항목 번호 {item}")
                if changed == official[item - 1]:
                    raise ValueError("고친 글이 원래 번역과 같습니다")
                degraded = list(official)
                degraded[item - 1] = changed
                d.degradations.mkdir(parents=True, exist_ok=True)
                (d.degradations / f"{p.page}.json").write_text(json.dumps(
                    {"page": p.page, "kind": kind, "item": item, d.out_key: degraded, "why": got.get("why", "")},
                    ensure_ascii=False, indent=1))
                row.update(bubble=item, changed=1)
            except Exception as e:
                row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
            w.writerow(row)
            f.flush()
            print(f"{n + 1}/{len(pages)} {p.page} {kind} 항목 {row['bubble'] or '-'} {row['seconds']}초 {row['error']}", flush=True)


if __name__ == "__main__":
    main()
