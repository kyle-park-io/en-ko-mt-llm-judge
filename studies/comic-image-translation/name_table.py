"""Round 2 (PLAN.md 10): the names the official Korean localizes, per episode, for the judge prompt.

results/false-alarms.md found that 10 of 30 sampled major errors on the official Korean were
localized names or free renderings (Pepper -> 후추, Ko -> 콤). This asks claude-sonnet-5-5
(isolated claude -p, text only) to list, for each episode, the proper names in the English
lettering of all its pages and how the official Korean renders them, and writes
cases/names.json ({episode: [{"en": ..., "ko": ...}]}). The Korean comes from the Pepper&Carrot
translation (CC BY 4.0, attribution in cases/README.md). Episodes already in the file are skipped.

Usage: uv run python studies/comic-image-translation/name_table.py
"""

from __future__ import annotations

import csv
import json

from page_cases import HERE, WORK, json_in
from translation_pipeline.claude_cli import ask
from translation_pipeline.comic_pages import bubbles

OUT = HERE / "cases" / "names.json"
MODEL = "claude-sonnet-5-5"
PROMPT = """Below are the English lettering and the official Korean lettering of every page of one Pepper&Carrot comic episode. Each page lists its English and Korean items separately.

{pages}

List every proper name in the English lettering (people, animals, places, schools of magic, currency, titles, named objects) and how the official Korean renders it, including names translated by meaning (for example Pepper -> 후추). Omit names you cannot find in the Korean. Reply with a JSON array and nothing else: [{{"en": "<English name>", "ko": "<Korean rendering>"}}]."""


def main() -> None:
    names = json.loads(OUT.read_text()) if OUT.exists() else {}
    rows = list(csv.DictReader((HERE / "cases" / "comic-pages.csv").open()))
    episodes = sorted({r["episode"] for r in rows if r["selected"] == "1"})
    for n, ep in enumerate(episodes, 1):
        if ep in names:
            continue
        parts = []
        for r in rows:
            if r["episode"] != ep or r["usable"] != "1":
                continue
            en, kr = ([b.text for b in bubbles((WORK / "svg" / ep / lang / f"{r['page']}.svg").read_bytes())]
                      for lang in ("en", "kr"))
            parts.append(f"Page {r['page']}\nEnglish: " + " | ".join(en) + "\nKorean: " + " | ".join(kr))
        try:
            reply = ask(PROMPT.format(pages="\n\n".join(parts)), model=MODEL)
            pairs = [{"en": str(d["en"]).strip(), "ko": str(d["ko"]).strip()} for d in json_in(reply.text, "[")
                     if str(d.get("en", "")).strip() and str(d.get("ko", "")).strip()]
            names[ep] = pairs
            OUT.write_text(json.dumps(names, ensure_ascii=False, indent=1) + "\n")
            print(f"{n}/{len(episodes)} {ep} 이름 {len(pairs)}개 {reply.seconds:.1f}초", flush=True)
        except Exception as e:
            print(f"{n}/{len(episodes)} {ep} 실패 {type(e).__name__}: {str(e)[:150]}", flush=True)


if __name__ == "__main__":
    main()
