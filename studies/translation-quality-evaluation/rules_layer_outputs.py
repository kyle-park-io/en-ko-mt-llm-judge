"""Write the production drafts with the rules-and-code layer applied, for MQM grading (question B1).

Pre-stated before running (2026-12-07): the layer only rewrites links, glossary terms and fixed
channel phrases, so the MQM pass rate of the drafts with the layer stays near the drafts' 79.7%
(106/133). If it falls clearly below, the report's line "keep the layer whatever the engine" changes.

Input (git-ignored): .work/herald-lineage/cases.jsonl, posted-urls.jsonl; rules/herald-rules.toml
Output (git-ignored): .work/translations/production-drafts-rules.jsonl ({item_id, output})
Then grade: uv run python studies/translation-quality-evaluation/grade_production_drafts.py \
            --translations production-drafts-rules
"""
import json
from pathlib import Path

from translation_pipeline.rules import apply_layer, load_rules

here = Path(__file__).parent
work = here.parents[1] / ".work"
rules = load_rules(here / "rules" / "herald-rules.toml")
link_map = {}
for line in (work / "herald-lineage" / "posted-urls.jsonl").read_text().splitlines():
    r = json.loads(line)
    if "0xMantleKR" in r["url"]:
        link_map.setdefault(r["item_id"].removeprefix("x:"), r["url"])
cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]
out = work / "translations" / "production-drafts-rules.jsonl"
changed = 0
with out.open("w", encoding="utf-8") as f:
    for c in cases:
        text, _ = apply_layer(c["draft"], link_map, rules)
        changed += text != c["draft"]
        f.write(json.dumps({"item_id": c["item_id"], "output": text}, ensure_ascii=False) + "\n")
print(f"{len(cases)}건을 썼고, 규칙 기반 후처리가 바꾼 글은 {changed}건입니다: {out}")
