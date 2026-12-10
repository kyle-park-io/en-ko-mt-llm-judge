"""The text each reviewer actually saw, for the herald cases a reviewer acted on (question A2, corrected).

pair_herald_edits.py paired the first agent draft with the last human entry. mantle-kr-herald's own
definition (src/domain/lineage/humanEdits.ts) is different: `translate:align` revises the draft every
two hours before a reviewer sees it, so the baseline is the last agent entry before the first human
one. Pairing against the first draft credits the reviewer with the alignment pass's work.

This script writes, for every case with at least one human entry, the baseline text as an engine
output, so grade_production_drafts.py --translations reviewed-baselines grades what the reviewer saw.
It also prints how each case splits:
  wrote   the reviewer saved text of their own (a human `translated` entry that differs from the baseline)
  approve the reviewer only approved; the approved text equals the baseline

Every post with a Claude draft and a human entry counts, including the 43 posts whose last human
entry equals the first draft. pair_herald_edits.py dropped those as "whitespace-only" because it
compares whitespace-normalized text, but all 43 are byte-identical: the reviewer approved the first
draft as it was. The X Article input failure (pair_herald_edits.py, first edited post) stays out.

Input (git-ignored): .work/herald-lineage/translated.jsonl, cases.jsonl (for the input-failure exclusion)
Output (git-ignored): .work/translations/reviewed-baselines.jsonl,
                      .work/herald-lineage/reviewed-cases.jsonl (source and baseline, for grading)
Output (committed): results/reviewed-baselines.csv (item_id, decision, baseline_is_first_draft)
No model calls. Usage: uv run python studies/translation-quality-evaluation/reviewed_baselines.py
"""
import collections
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / ".work"
norm = lambda s: " ".join((s or "").split())

rows = [json.loads(l) for l in open(WORK / "herald-lineage/translated.jsonl", encoding="utf-8")]
cases = [json.loads(l) for l in open(WORK / "herald-lineage/cases.jsonl", encoding="utf-8")]
by = collections.defaultdict(list)
for r in rows:
    if r["status"] != "reverted":
        by[r["item_id"]].append(r)

case_ids = {c["item_id"] for c in cases}
INPUT_FAILURE = "x:2089763809766371715"  # results/herald-edits.csv #0, X Article link only
out, table, count, rcases = [], [], collections.Counter(), []
for iid in sorted(by):
    c = {"item_id": iid}
    if iid == INPUT_FAILURE:
        continue
    rs = sorted(by[iid], key=lambda r: (r["at"], r["ordinal"]))
    if not any(r["actor"] == "agent" for r in rs):
        continue
    first_human = next((i for i, r in enumerate(rs) if r["actor"] == "human"), None)
    if first_human is None:
        count["no human entry"] += 1
        continue
    agents = [r for r in rs[:first_human] if r["actor"] == "agent"]
    if not agents:
        count["human entry before any draft"] += 1
        continue
    base, first = agents[-1]["content"].strip(), agents[0]["content"].strip()
    humans = [r for r in rs[first_human:] if r["actor"] == "human"]
    wrote = any(r["status"] == "translated" and norm(r["content"]) != norm(base) for r in humans)
    approved_text = humans[-1]["content"].strip()
    decision = "wrote" if wrote else "approve"
    if decision == "approve" and norm(approved_text) != norm(base):
        decision = "approve-later-text"  # approved a text that is not the baseline (align ran in between)
    count[decision] += 1
    out.append({"item_id": iid, "output": base})
    rcases.append({"item_id": iid, "status": decision, "source": agents[-1]["source_text"], "draft": base,
                   "final": approved_text})
    table.append({"item_id": iid, "decision": decision, "in_133_cases": iid in case_ids,
                  "baseline_is_first_draft": norm(base) == norm(first)})

(WORK / "translations").mkdir(exist_ok=True)
with open(WORK / "translations/reviewed-baselines.jsonl", "w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(WORK / "herald-lineage/reviewed-cases.jsonl", "w", encoding="utf-8") as f:
    for r in rcases:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(HERE / "results/reviewed-baselines.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(table[0]))
    w.writeheader()
    w.writerows(table)
print(dict(count))
print("in the 133 cases:", collections.Counter((t["decision"], t["in_133_cases"]) for t in table))
print("baseline equals the first draft:", sum(t["baseline_is_first_draft"] for t in table), "/", len(table))
