"""Track B1 next round, question B2 (docs/program/PLAN.md 3.1): settle each episode's first-appearing
names once, before translating its pages.

The prior-episode table (page_cases.prior_names_for) left 67 of the 197 reference names uncovered,
because they first appear in the episode being translated (results/b1-prior-names.md). A running
series meets such a name before any official Korean exists, so this asks the translating model
(claude-opus-5-5, isolated claude -p, text only) once per episode: given the English lettering of the
episode's selected pages and the table the series already has, list the proper names not in that
table and choose one Korean rendering for each. No official Korean is shown. translate_pages.py
--engine claude-text-prior-new then passes the prior table plus these renderings.

Pre-stated before running (2026-12-07, studies/comic-image-translation/PLAN.md 13): the share of
pages whose translation uses the reference Korean for their first-appearing names rises over
claude-text-prior; the judged pass rate may fall where a chosen rendering differs from the reference
names in the judge prompt. Stop rule: if the reference-match share does not rise, stop the line.

Writes results/new-names.json ({episode: [{"en": ..., "ko": ...}]}); episodes already there are skipped.
Usage: uv run python studies/comic-image-translation/new_names.py [--out new-names-r2.json]
       --out writes another file under results/, to measure how much the proposals move across runs
       (docs/program/PLAN.md 9.3 item 3).
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict

from page_cases import RESULTS, json_in, prior_table_for, selected_pages
from translation_pipeline.claude_cli import ask

OUT = RESULTS / "new-names.json"
MODEL = "claude-opus-5-5"
PROMPT = """You are localizing a running comic series into Korean. Below is the English lettering of the pages of one episode, and the table of Korean name renderings the series already uses from earlier episodes.

Known names (English -> Korean):
{known}

English lettering of this episode:
{pages}

List every proper name in this episode's English lettering (people, animals, places, schools of magic, currency, titles, named objects) that is not in the known table, and choose one Korean rendering for each that a Korean reader of this series would expect. Reply with a JSON array and nothing else: [{{"en": "<English name>", "ko": "<Korean rendering>"}}]. Reply [] if there is none."""


def main() -> None:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="", help="results/ 아래 다른 파일 이름(반복 실행)")
    args = ap.parse_args()
    if args.out:
        OUT = RESULTS / args.out
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    by_episode = defaultdict(list)
    for p in selected_pages():
        by_episode[p.episode].append(p)
    for n, (episode, pages) in enumerate(sorted(by_episode.items()), 1):
        if episode in done:
            continue
        known = prior_table_for(pages[0])
        prompt = PROMPT.format(
            known="\n".join(f"- {en} -> {ko}" for en, ko in known) or "- (none yet)",
            pages="\n\n".join(f"Page {p.page}:\n" + "\n".join(p.en) for p in pages))
        try:
            reply = ask(prompt, model=MODEL)
            names = [d for d in json_in(reply.text, "[") if isinstance(d, dict) and d.get("en") and d.get("ko")]
            known_cf = {en.casefold() for en, _ in known}
            done[episode] = [d for d in names if d["en"].casefold() not in known_cf]
            OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(f"{n}/{len(by_episode)} {episode} 새 이름 {len(done[episode])}개 {reply.seconds:.1f}초 ${reply.cost_usd}", flush=True)
        except Exception as e:
            print(f"{n}/{len(by_episode)} {episode} 실패 {type(e).__name__}: {str(e)[:120]}", flush=True)


if __name__ == "__main__":
    main()
