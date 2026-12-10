"""mantle-kr-herald 계보에서 Claude 초안과 사람이 마지막으로 고친 번역을 짝짓는다.

입력: dump_herald_lineage.mjs가 만든 .work/herald-lineage/translated.jsonl (git 밖)
출력: .work/herald-lineage/pairs.json, hunks.txt, cases.jsonl (git 밖), cases/herald-cases.csv(링크와 상태만), 표준 출력에 건수
초안은 글마다 첫 agent 행이다(mantle-kr-herald src/domain/lineage/models.ts의 LineageActor 주석).
"""
import collections, difflib, json, re, sys
from pathlib import Path

work = Path(sys.argv[1] if len(sys.argv) > 1 else ".work/herald-lineage")
rows = [json.loads(l) for l in (work / "translated.jsonl").open()]
by = collections.defaultdict(list)
for r in rows:
    by[r["item_id"]].append(r)
stats, pairs, cases = collections.Counter(), [], []
for iid, rs in by.items():
    rs = [r for r in rs if r["status"] != "reverted"]
    agents = [r for r in rs if r["actor"] == "agent"]
    if not agents:
        stats["초안 행 없음(2026-08-18 전 기록)"] += 1
        continue
    d = agents[0]
    later = [r for r in rs if r["actor"] == "human" and (r["at"], r["ordinal"]) > (d["at"], d["ordinal"])]
    if not later:
        stats["사람 수정 없음"] += 1
        cases.append(dict(item_id=iid, status="accepted", source=d["source_text"], draft=d["content"].strip(),
                          final=d["content"].strip()))
        continue
    a, b = d["content"].strip(), later[-1]["content"].strip()
    if " ".join(a.split()) == " ".join(b.split()):
        stats["공백만 바꿈"] += 1
        continue
    stats["사람 수정 있음"] += 1
    pairs.append(dict(item_id=iid, source=d["source_text"], draft=a, final=b,
                      ratio=round(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 3)))
    cases.append(dict(item_id=iid, status="edited", source=d["source_text"], draft=a, final=b))
(work / "pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=1))
# Evaluation cases: every post with a Claude draft and either a human edit or no edit at all.
# Whitespace-only edits are left out; the first edited post (index 0) is left out because its
# source held only an X Article link, an input failure no translation engine can fix.
cases = [c for c in cases if c["item_id"] != pairs[0]["item_id"]]
with (work / "cases.jsonl").open("w") as f:
    for c in sorted(cases, key=lambda c: c["item_id"]):
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
manifest = Path(__file__).parent / "cases" / "herald-cases.csv"
manifest.parent.mkdir(exist_ok=True)
with manifest.open("w") as f:
    f.write("item_id,link,status,source_chars\n")
    for c in sorted(cases, key=lambda c: c["item_id"]):
        f.write(f'{c["item_id"]},https://x.com/i/status/{c["item_id"].removeprefix("x:")},{c["status"]},{len(c["source"] or "")}\n')
tok = lambda s: re.findall(r"\s+|[^\s]+", s)
with (work / "hunks.txt").open("w") as f:
    for i, p in enumerate(pairs):
        a, b = tok(p["draft"]), tok(p["final"])
        print(f"=== #{i} {p['item_id']} 유사도 {p['ratio']}", file=f)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op != "equal":
                print(f"  [{op}] 「{''.join(a[i1:i2])}」→「{''.join(b[j1:j2])}」".replace("\n", "⏎"), file=f)
print(dict(stats))
