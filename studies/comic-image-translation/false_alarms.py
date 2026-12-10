"""Why the judge marks major errors on the official Korean (results/false-alarms.md).

sample: draws 30 of the major or critical errors the Claude judge put on the official Korean
(run 1, all three conditions) with seed 20261204 and writes them, with the English lettering
and the Korean items around the flagged one, to .work/comic/false-alarms/sample.txt.
second: asks claude-sonnet-5-5 (isolated claude -p) to label the same 30 with the label
definitions of results/false-alarms.md, without the first annotator's labels, and writes
.work/comic/false-alarms/second-annotator.json. The labels of both annotators and the final
label are in results/false-alarms.csv.

Usage: uv run python studies/comic-image-translation/false_alarms.py sample|second [claude|claude-r2]
Round 2 (claude-r2) reads results/judge-detection-r2.csv and writes sample-r2.txt and second-annotator-r2.json.
"""

from __future__ import annotations

import csv
import json
import random
import sys

from page_cases import RESULTS, WORK, json_in, selected_pages

OUT_DIR = WORK / "false-alarms"
SEED, SIZE = 20261204, 30
LABELS = """Each item below is one error that an LLM judge marked major on the OFFICIAL Korean translation of a Pepper&Carrot comic page. EN lists the English lettering, KR the Korean items around the flagged one (the two lists are numbered separately; translators may split, merge or reorder items).

Label each item with exactly one letter:
A real error: the Korean changes the meaning of the English it translates, or has a spelling or typing mistake.
B localization or free rendering: names, currency, sound effects or sentence structure changed for Korean readers (for example Pepper -> 후추, Ko -> 콤), but the meaning of the scene is kept.
C item mismatch: the flagged Korean item corresponds to a different English item than the one with the same number, because the Korean splits, merges or reorders items; read against its real English counterpart it is fine.
D over-severe: the Korean keeps the meaning and only loses a small nuance or is nearly the same, so the error is at most minor.

Reply with a JSON array of 30 objects and nothing else: {"n": <item number>, "label": "A|B|C|D"}."""


JUDGE = sys.argv[2] if len(sys.argv) > 2 else "claude"
SUFFIX = "" if JUDGE == "claude" else "-" + JUDGE.split("-")[-1]


def major_errors() -> list[tuple[str, str, dict]]:
    errs = []
    for r in csv.DictReader((RESULTS / f"judge-detection{SUFFIX}.csv").open()):
        if r["variant"] != "official" or r["run"] != "1" or r["error"]:
            continue
        reply = (WORK / "outputs" / "judge" / r["judge"] / f"{r['page']}.official.{r['condition']}.1.txt").read_text()
        errs += [(r["page"], r["condition"], e) for e in json_in(reply, "[")
                 if str(e.get("severity", "")).lower() in ("major", "critical")]
    return errs


def sample() -> None:
    pages = {p.page: p for p in selected_pages()}
    errs = major_errors()
    random.seed(SEED)
    picked = random.sample(errs, SIZE)
    lines = []
    for k, (page, cond, e) in enumerate(picked, 1):
        p = pages[page]
        i = int(e["item"]) if str(e.get("item", "")).isdigit() else 0
        lines.append(f"### {k}. {page} {cond} 항목 {i} {e.get('category')} {e.get('severity')} span={e.get('span')!r}")
        lines.append("EN: " + " | ".join(f"{j}.{t}" for j, t in enumerate(p.en, 1))[:900])
        lo, hi = max(1, i - 1), min(len(p.kr), i + 1)
        lines.append("KR: " + " | ".join(f"{j}.{p.kr[j - 1]}" for j in range(lo, hi + 1)) + f" (전체 {len(p.kr)}, EN {len(p.en)})")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"sample{SUFFIX}.txt").write_text("\n".join(lines) + "\n")
    print(f"주요 오류 {len(errs)}개 가운데 {SIZE}개를 뽑았습니다: {OUT_DIR / f'sample{SUFFIX}.txt'}")


def second() -> None:
    from translation_pipeline.claude_cli import ask
    reply = ask(LABELS + "\n\n" + (OUT_DIR / f"sample{SUFFIX}.txt").read_text(), model="claude-sonnet-5-5")
    labels = json_in(reply.text, "[")
    (OUT_DIR / f"second-annotator{SUFFIX}.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1))
    print(f"{len(labels)}개 판정, {reply.seconds:.1f}초")


if __name__ == "__main__":
    {"sample": sample, "second": second}[sys.argv[1] if len(sys.argv) > 1 else ""]()
