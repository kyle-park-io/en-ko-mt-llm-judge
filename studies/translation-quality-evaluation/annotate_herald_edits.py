"""Annotate the 42 human edits a second time with claude-sonnet-5-5 as an independent MQM annotator.

The first annotation (results/herald-edits.csv, column 오류 갈래) was made by one laptop session on
2026-12-03. This script asks a second annotator, blind to that label and to the laptop session's
re-judgment of 10 posts (desktop request 2026-12-03, section 3.2), to label every edited span with
an MQM category and with whether the edit was needed. agreement_herald_edits.py then compares them.

Input (git-ignored): .work/herald-lineage/pairs.json, .work/herald-lineage/hunks.txt
Output (git-ignored): .work/annotation/herald-edits.claude-sonnet-5-5.jsonl (raw answers)
Output: results/herald-edits-annotation.csv (post link, span number, labels; no post text)
Resumes: posts already parsed in the jsonl are skipped.
Run: systemd-run --user --scope -q -p MemoryMax=1G -p MemorySwapMax=0 \
     uv run python studies/translation-quality-evaluation/annotate_herald_edits.py [--limit N]

Sources the instruction quotes:
- MQM Error Typology, https://themqm.org/error-types-2/typology/ (the seven top-level categories)
- Freitag et al. 2021, https://arxiv.org/abs/2104.14478, table 12 (context rule, first matching category)
- de Almeida & O'Brien 2010, EAMT (essential and preferential changes)
"""
import argparse
import csv
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

MODEL = "claude-sonnet-5-5"
# The laptop grading of 133 posts took a median of 7.7 s per call with the same isolation
# (desktop request 2026-12-03, section 3.3); 180 s is the grader's limit and is kept here.
REQUEST_TIMEOUT_S = 180
MAX_TRIES = 3
# A span longer than this is cut in the prompt; only post #0 (a whole article pasted over a link) has one.
MAX_SPAN_CHARS = 600

CATEGORIES = ["Accuracy", "Linguistic conventions", "Terminology", "Style", "Locale conventions",
              "Audience appropriateness", "Design and markup", "No error", "Input failure"]

here = Path(__file__).parent
work = here.parents[1] / ".work"
ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=0)
args = ap.parse_args()

pairs = json.load((work / "herald-lineage" / "pairs.json").open())


def read_hunks(path):
    """hunks.txt blocks: '=== #N item_id 유사도 x' then lines '  [op] 「a」→「b」'."""
    posts, cur = {}, None
    for line in path.read_text().splitlines():
        m = re.match(r"=== #(\d+) (\S+)", line)
        if m:
            cur = posts.setdefault(int(m.group(1)), {"item_id": m.group(2), "spans": []})
            continue
        m = re.match(r"\s+\[(\w+)\] 「(.*)」→「(.*)」$", line)
        if m and cur is not None:
            cur["spans"].append({"op": m.group(1), "draft": m.group(2), "final": m.group(3)})
    return posts


hunks = read_hunks(work / "herald-lineage" / "hunks.txt")
assert len(hunks) == len(pairs), (len(hunks), len(pairs))
for n, p in enumerate(pairs):
    assert hunks[n]["item_id"] == p["item_id"], n

rules_text = "\n\n".join(f"# {f.name}\n{f.read_text()}" for f in sorted((here / "rules").glob("*.toml")))

SYSTEM = f"""You are a professional MQM annotator for English-to-Korean translation of social media posts \
for a Korean community account of a blockchain project (Mantle). A machine draft was edited by a human \
before posting. For every edited span, decide what kind of problem (if any) the edit fixed in the draft.

MQM top-level categories (MQM Error Typology, themqm.org):
- Terminology: the translation "does not conform to normative domain or organizational terminology standards".
- Accuracy: the target does not accurately reflect the source (mistranslation, omission, addition, untranslated).
- Linguistic conventions: errors in the formal correctness of the Korean (grammar, particles, word order, \
spelling, punctuation), independent of meaning.
- Style: the text is correct but deviates "from organizational style guides" or is awkward or unidiomatic.
- Locale conventions: the translation "violates locale-specific content or formatting requirements for \
data elements" (dates, numbers, links that must point to the locale's own resources).
- Audience appropriateness: content unsuited to the target audience.
- Design and markup: formatting, markup, layout.
Two more labels outside the typology:
- No error: the draft was already correct and the edit is a preference.
- Input failure: the draft is wrong because the source text given to the translator was missing or broken.

Annotation rules (Freitag et al. 2021, Google MQM guidelines, table 12):
- "if a translation might be questionable on its own but is fine in the context of the document, it should \
not be considered erroneous".
- When a span fits several categories, "choose the first matching category listed in the error typology \
(eg, Accuracy, then Fluency, then Terminology, etc)". Use this order: Accuracy, Linguistic conventions, \
Terminology, Style, Locale conventions, Audience appropriateness, Design and markup.

Necessity of each edit, on two separate axes (de Almeida & O'Brien 2010 call edits that are not needed \
"Preferential Changes", "normally outside the scope of PE"):
- language_need: "essential" if the draft was wrong as a Korean rendering of the source (meaning or \
grammar); "preferential" if the draft was acceptable Korean with the same meaning.
- channel_need: "essential" if the draft broke the channel's own term or phrase standard listed below \
(or an evident account convention such as linking the Korean account's post); "none" otherwise.
Label a span "No error" only when both axes are not essential.

The channel's term and phrase standard (TOML; pattern is a regex in the draft, replacement is the channel form):
{rules_text}

Answer with JSON only, no prose and no code fence:
{{"spans": [{{"span": <number>, "category": <one of {CATEGORIES}>, "subcategory": <short English \
subcategory such as Mistranslation, Addition, Grammar, Awkward, Proper name, or "">, \
"language_need": "essential"|"preferential", "channel_need": "essential"|"none", \
"reason": <one short sentence>}}, ...]}}
Give exactly one object for every numbered span, in order."""


def cut(s):
    return s if len(s) <= MAX_SPAN_CHARS else s[:MAX_SPAN_CHARS] + f" …[{len(s) - MAX_SPAN_CHARS} more characters]"


def prompt(p, spans):
    lines = [f"SOURCE (English):\n{p['source']}", f"DRAFT (machine, Korean):\n{p['draft']}",
             f"POSTED (after human edit, Korean):\n{p['final']}", "EDITED SPANS (draft → posted):"]
    for i, s in enumerate(spans, 1):
        lines.append(f"{i}. [{s['op']}] 「{cut(s['draft'])}」 → 「{cut(s['final'])}」")
    return "\n\n".join(lines)


# Same isolation as grade_production_drafts.py: no hooks, CLAUDE.md, memory, tools or MCP, empty folder.
CLAUDE_ENV = {**os.environ, "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
CLAUDE_ARGS = ["claude", "-p", "--setting-sources", "", "--settings", '{"disableAllHooks":true}', "--tools", "",
               "--disable-slash-commands", "--no-session-persistence", "--strict-mcp-config",
               "--model", MODEL, "--system-prompt", SYSTEM, "--output-format", "json"]
BLANK = Path(tempfile.mkdtemp(prefix="annotation-"))


def ask(text):
    r = subprocess.run(CLAUDE_ARGS, input=text, capture_output=True, text=True, cwd=BLANK, env=CLAUDE_ENV,
                       timeout=REQUEST_TIMEOUT_S)
    if r.returncode != 0:
        raise RuntimeError(f"claude -p exit {r.returncode}: {(r.stderr or r.stdout)[:200]}")
    d = json.loads(r.stdout)
    if d.get("is_error"):
        raise RuntimeError(f"claude -p error: {str(d.get('result'))[:200]}")
    return d["result"], d.get("total_cost_usd")


def parse(answer, n_spans):
    m = re.search(r"\{.*\}", answer, re.S)
    if not m:
        return None
    try:
        spans = json.loads(m.group(0))["spans"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    if len(spans) != n_spans or [s.get("span") for s in spans] != list(range(1, n_spans + 1)):
        return None
    for s in spans:
        if s.get("category") not in CATEGORIES or s.get("language_need") not in ("essential", "preferential") \
                or s.get("channel_need") not in ("essential", "none"):
            return None
    return spans


out_jsonl = work / "annotation" / f"herald-edits.{MODEL}.jsonl"
out_csv = here / "results" / "herald-edits-annotation.csv"
out_jsonl.parent.mkdir(parents=True, exist_ok=True)
done = ({r["number"] for r in map(json.loads, out_jsonl.read_text().splitlines()) if r["parsed"]}
        if out_jsonl.exists() else set())
todo = [n for n in range(len(pairs)) if n not in done]
if args.limit:
    todo = todo[: args.limit]
print(f"전체 {len(pairs)}건, 이미 판정 {len(done)}건, 이번 {len(todo)}건", flush=True)

for k, n in enumerate(todo, 1):
    p, spans = pairs[n], hunks[n]["spans"]
    started, answer, parsed, failure, cost = time.monotonic(), None, None, "", None
    for _ in range(MAX_TRIES):
        try:
            answer, cost = ask(prompt(p, spans))
            parsed = parse(answer, len(spans))
            if parsed is not None:
                break
            failure = "답을 읽지 못함"
        except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
            failure = str(e)[:200]
    rec = {"number": n, "item_id": p["item_id"], "model": MODEL, "answer": answer, "parsed": parsed is not None,
           "spans": parsed or [], "failure": "" if parsed else failure, "cost_usd": cost,
           "seconds": round(time.monotonic() - started, 1)}
    with out_jsonl.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{k}/{len(todo)} #{n} 구간 {len(spans)} {'읽음' if parsed else '실패: ' + failure} {rec['seconds']}s",
          flush=True)

# Rebuild the csv from the latest parsed record of each post.
latest = {}
for r in map(json.loads, out_jsonl.read_text().splitlines()):
    if r["parsed"]:
        latest[r["number"]] = r
with out_csv.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["번호", "원문 링크", "구간", "MQM 갈래", "하위 갈래", "언어 기준 필요성", "채널 기준 필요성"])
    for n in sorted(latest):
        link = "https://x.com/i/status/" + latest[n]["item_id"].split(":", 1)[1]
        for s in latest[n]["spans"]:
            w.writerow([n, link, s["span"], s["category"], s["subcategory"], s["language_need"], s["channel_need"]])
print(f"판정한 글 {len(latest)}/{len(pairs)}건, {out_csv}", flush=True)
