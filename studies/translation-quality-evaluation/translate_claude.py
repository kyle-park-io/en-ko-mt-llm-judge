"""Translate the herald cases' English sources with one plain instruction to Claude through `claude -p`.

This is the simplest system of the general-LLM-API class (PLAN.md sections 4 and 6): no glossary,
no examples, no channel style guide. Against the production drafts (Opus 5.5 with the production
prompt and glossary) it shows what the prompt and glossary add. The model is claude-opus-5-5, not
the grader's claude-sonnet-5-5, so the grader does not score its own model's output.

Input (git-ignored): .work/herald-lineage/cases.jsonl
Output (git-ignored): .work/translations/<model>-zeroshot.jsonl (item_id, model, output, seconds, cost_usd);
  --run 2 and 3 go to .work/translations/repeats/<model>-zeroshot-r<N>.jsonl (PLAN.md section 5, three runs)
Resumes: posts already in the jsonl are skipped. A failed call is printed and skipped, not written.
Run: uv run python studies/translation-quality-evaluation/translate_claude.py [--model M] [--limit N]
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))
from translation_pipeline.claude_cli import ask  # noqa: E402

INSTRUCTION = (
    "Translate the following English social media post into natural Korean. "
    "Keep URLs, @handles, $tickers and hashtags exactly as they are. "
    "Reply with the Korean translation only.\n\n"
)

here = Path(__file__).parent
work = here.parents[1] / ".work"
ap = argparse.ArgumentParser()
ap.add_argument("--model", default="claude-opus-5-5")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--run", type=int, default=1, help="반복 회차. 1은 지표 계산이 읽는 본 출력, 2와 3은 같은 입력에 같은 출력이 나오는지 보는 반복")
args = ap.parse_args()

# 반복 회차는 translations/repeats/에 둔다. score_translations.py는 translations/*.jsonl만 읽어 회차가 엔진으로 섞이지 않는다.
out = (work / "translations" / f"{args.model}-zeroshot.jsonl" if args.run == 1
       else work / "translations" / "repeats" / f"{args.model}-zeroshot-r{args.run}.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
def read_done(path: Path) -> set[str]:
    """Item ids already translated. A line cut off when the machine stopped (NUL bytes, half JSON) is skipped
    and counted, so the run resumes from it instead of stopping (2026-12-06: a session crash left one such line)."""
    if not path.exists():
        return set()
    ids, broken = set(), 0
    for line in path.read_text(errors="replace").splitlines():
        try:
            ids.add(json.loads(line)["item_id"])
        except (json.JSONDecodeError, KeyError, TypeError):
            broken += bool(line)
    if broken:
        print(f"읽지 못한 줄 {broken}개를 건너뜁니다. 그 글은 다시 번역합니다.", flush=True)
    return ids


done = read_done(out)
cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]
todo = [c for c in cases if c["item_id"] not in done][: args.limit or None]
print(f"전체 {len(cases)}건, 이미 번역 {len(done)}건, 이번 {len(todo)}건, 모델 {args.model}", flush=True)

failed = 0
with out.open("a") as f:
    for i, c in enumerate(todo, 1):
        try:
            r = ask(INSTRUCTION + c["source"], model=args.model)
        except (subprocess.SubprocessError, RuntimeError, ValueError, KeyError) as e:
            failed += 1
            print(f"{i}/{len(todo)} {c['item_id']} 실패: {type(e).__name__}", flush=True)
            continue
        rec = dict(item_id=c["item_id"], model=args.model, output=r.text.strip(),
                   seconds=round(r.seconds, 2), cost_usd=r.cost_usd)
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        print(f"{i}/{len(todo)} {c['item_id']} {rec['seconds']}s", flush=True)
print(f"끝: 이번 {len(todo) - failed}건 번역, 실패 {failed}건", flush=True)
