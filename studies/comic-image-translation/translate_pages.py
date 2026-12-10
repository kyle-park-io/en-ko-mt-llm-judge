"""Experiment B (PLAN.md 5.1): translate each page's English lettering into Korean, with and without the image.

Engines: opus-mt (text, item by item), claude-text and claude-image (claude-opus-5-5, the model
the herald production drafts used; with the image it is told to use the page for speakers,
honorifics and referents), qwen-text and qwen-image (Qwen3-VL-4B in 4 bits on the desktop GPU,
open_models.py, with the same prompts).

Writes results/translations.csv (page, engine, counts, time) and the Korean to
results/translations/<engine>/<page>.json, committed with the Pepper&Carrot attribution in
cases/README.md. Done pages are skipped.

Usage: uv run python studies/comic-image-translation/translate_pages.py --engine claude-image [--limit 20]
       desktop: ... translate_pages.py --engine qwen-image [--dtype bfloat16]
"""

from __future__ import annotations

import argparse
import csv
import json
import time

from page_cases import (DIRECTIONS, KO_EN, RESULTS, ROOT, TRANSLATIONS, json_in, names_for, new_names_for, prior_names_for,
                        selected_pages)
from translation_pipeline.claude_cli import ask

CLAUDE_MODEL = "claude-opus-5-5"
OPUS = "Helsinki-NLP/opus-mt-tc-big-en-ko"
OUT = RESULTS / "translations.csv"
FIELDS = ["episode", "page", "engine", "model", "n_items", "n_out", "seconds", "cost_usd", "error"]
TASK = ("Translate the lettered texts of one comic page from English into Korean for Korean readers. "
        "Keep one Korean item per English item, in the same order. Reply with a JSON array of Korean strings and nothing else.")
# Experiment C2 (ko-en): the same two Claude engines with the languages swapped. Only these two exist
# for ko-en; the name-table, prior-episode, Qwen and opus-mt engines are en-ko material.
TASK_KO_EN = ("Translate the lettered texts of one comic page from Korean into English for English readers. "
              "Keep one English item per Korean item, in the same order. Reply with a JSON array of English strings and nothing else.")
INTRO_KO_EN = {
    "claude-text": "",
    "claude-image": "Open page.jpg, the page these texts are lettered on. Use what it shows to choose speakers, "
                    "addressees, the subjects and pronouns Korean leaves out, referents and tone. ",
}
NAMES_KO = {"English": "영어", "Korean": "한국어"}
QWEN_MODEL = "Qwen/Qwen3-VL-4B-Instruct"
INTRO = {
    "claude-text": "",
    "claude-image": "Open page.jpg, the page these texts are lettered on. Use what it shows to choose speakers, "
                    "addressees, honorifics and speech levels, referents and tone. ",
}
INTRO["qwen-text"], INTRO["qwen-image"] = INTRO["claude-text"], INTRO["claude-image"]
# Engines ending in -names get the page's official name renderings (cases/names.json), as
# production translation passes a glossary of character names; they write their own CSV so the
# desktop can append to translations.csv at the same time (PLAN.md 10, round 2 experiment B).
for _e in ("claude-text", "claude-image", "qwen-text", "qwen-image"):
    INTRO[f"{_e}-names"] = INTRO[_e]
NAMES_OUT = RESULTS / "translations-names.csv"
# Track B1 (docs/program/PLAN.md 3): the same text prompt with a name table built only from
# earlier episodes (page_cases.prior_names_for), the table a running series actually has.
INTRO["claude-text-prior"] = INTRO["claude-text"]
PRIOR_OUT = RESULTS / "translations-prior.csv"
# Question B2 next round (new_names.py): the prior table plus the renderings chosen once per episode
# for its first-appearing names, before any page of the episode is translated.
INTRO["claude-text-prior-new"] = INTRO["claude-text"]
PRIOR_NEW_OUT = RESULTS / "translations-prior-new.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["opus-mt", *INTRO], required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dtype", default="float16", help="Qwen3-VL 계산 자료형(float16 답이 비거나 깨지면 bfloat16)")
    ap.add_argument("--direction", choices=list(DIRECTIONS), default="en-ko",
                    help="en-ko: 원래 연구. ko-en: C2(한국어를 영어로). 결과는 results/ko-en/ 아래에 따로 씀")
    args = ap.parse_args()
    d = DIRECTIONS[args.direction]
    if d is KO_EN and args.engine not in INTRO_KO_EN:
        ap.error("ko-en은 claude-text와 claude-image만 지원합니다")
    global OUT
    if d is KO_EN:
        OUT = d.results / "translations.csv"
    if args.engine.endswith("-names"):
        OUT = NAMES_OUT
    if args.engine.endswith("-prior"):
        OUT = PRIOR_OUT
    if args.engine.endswith("-prior-new"):
        OUT = PRIOR_NEW_OUT
    pages = selected_pages(args.limit)
    done = set()
    if OUT.exists():
        done = {(r["page"], r["engine"]) for r in csv.DictReader(OUT.open()) if not r["error"]}
    mt = None
    if args.engine == "opus-mt":
        from translation_pipeline.opus_mt import OpusMT
        mt = OpusMT(OPUS, ROOT / ".work")
    qwen = None
    if args.engine.startswith("qwen"):
        import open_models
        qwen = open_models.get("qwen", dtype=args.dtype)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        # Decide on the header after opening: two engines started together on 2026-12-04 both saw
        # no file, and one wrote its header after the other's first row.
        if f.tell() == 0:
            w.writeheader()
            f.flush()
        for n, p in enumerate(pages, 1):
            if (p.page, args.engine) in done:
                continue
            source = p.source_items(d)
            row = {"episode": p.episode, "page": p.page, "engine": args.engine,
                   "model": OPUS if mt else QWEN_MODEL if qwen else CLAUDE_MODEL, "n_items": len(source),
                   "n_out": "", "seconds": "", "cost_usd": "", "error": ""}
            try:
                if mt:
                    started = time.monotonic()
                    korean = mt.translate_lines(p.en)
                    row["seconds"] = f"{time.monotonic() - started:.1f}"
                else:
                    items = "\n".join(f"{i}. {e}" for i, e in enumerate(source, 1))
                    intro, task = (INTRO_KO_EN[args.engine], TASK_KO_EN) if d is KO_EN else (INTRO[args.engine], TASK)
                    prompt = f"{intro}{task}\n\n{items}"
                    if args.engine.endswith("-names"):
                        pairs = names_for(p)
                        if pairs:
                            prompt += ("\n\nUse these official Korean renderings of the names on this page:\n"
                                       + "\n".join(f"- {d['en']} -> {d['ko']}" for d in pairs))
                    if args.engine.endswith(("-prior", "-prior-new")):
                        pairs = prior_names_for(p)
                        if pairs:
                            prompt += ("\n\nUse these Korean renderings of names from the earlier episodes of this series:\n"
                                       + "\n".join(f"- {d['en']} -> {d['ko']}" for d in pairs))
                    if args.engine.endswith("-prior-new"):
                        fresh = new_names_for(p)
                        if fresh:
                            prompt += ("\n\nUse these Korean renderings chosen for names that first appear in this episode:\n"
                                       + "\n".join(f"- {d['en']} -> {d['ko']}" for d in fresh))
                    if qwen:
                        reply = qwen.ask(prompt, image=p.image if args.engine.startswith("qwen-image") else None)
                    else:
                        images = {"page.jpg": p.source_image(d)} if args.engine.startswith("claude-image") else None
                        reply = ask(prompt, model=CLAUDE_MODEL, images=images)
                    row.update(seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
                    korean = json_in(reply.text, "[")
                    if not all(isinstance(k, str) for k in korean):
                        raise ValueError("문자열이 아닌 항목")
                row["n_out"] = len(korean)
                if len(korean) != len(source):
                    raise ValueError(f"항목 수가 다릅니다: {NAMES_KO[d.source]} {len(source)}, {NAMES_KO[d.target]} {len(korean)}")
                path = d.translations / args.engine / f"{p.page}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"page": p.page, "engine": args.engine, d.out_key: korean},
                                           ensure_ascii=False, indent=1))
            except Exception as e:
                row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
            w.writerow(row)
            f.flush()
            print(f"{n}/{len(pages)} {p.page} {args.engine} {row['seconds']}초 {row['error']}", flush=True)


if __name__ == "__main__":
    main()
