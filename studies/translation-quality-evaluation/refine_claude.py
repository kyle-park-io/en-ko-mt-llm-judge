"""Step 4 (PLAN.md 13.3): add an error-estimate step and a refine step to the one-instruction Claude row.

The first translation is not made again: each post's existing one-instruction translation
(.work/translations/claude-opus-5-5-zeroshot.jsonl) goes to claude-opus-5-5 with the English source and
the request to list its errors (TEaR's "Estimate", Feng et al. 2024, arXiv 2402.16379). If it lists
none, the translation is kept as it is; otherwise a second call gets the source, the translation and
the list and returns the corrected Korean ("Refine"). The grader's model (claude-sonnet-5-5) and its
prompt are not shown to either call, so the row differs from the one-instruction row only by the
added steps.

Input (git-ignored): .work/herald-lineage/cases.jsonl, .work/translations/claude-opus-5-5-zeroshot.jsonl
Output (git-ignored): .work/translations/claude-opus-5-5-refine.jsonl
  (item_id, model, output, errors, changed, seconds, cost_usd)
Resumes: posts already in the output are skipped; a failed call is printed and skipped, not written.
Run: uv run python studies/translation-quality-evaluation/refine_claude.py [--limit N] [--workers 4]
"""

import argparse
import json
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))
from translation_pipeline.claude_cli import ask  # noqa: E402

MODEL = "claude-opus-5-5"
ESTIMATE = (
    "Below are an English social media post and its Korean translation. List the translation's errors "
    "that a Korean reader would notice or that change the meaning: mistranslations, omissions, additions, "
    "wrong terms, and unnatural Korean. One error per line as \"- <Korean span>: <what is wrong>\". "
    "URLs, @handles, $tickers and hashtags must stay exactly as in the English. If there is no such "
    "error, reply with exactly NO ERRORS.\n\nEnglish:\n{source}\n\nKorean:\n{target}\n"
)
REFINE = (
    "Below are an English social media post, its Korean translation, and a list of errors found in the "
    "translation. Rewrite the Korean translation so it fixes those errors and changes nothing else. "
    "Keep URLs, @handles, $tickers and hashtags exactly as they are. Reply with the Korean translation "
    "only.\n\nEnglish:\n{source}\n\nKorean:\n{target}\n\nErrors:\n{errors}\n"
)

here = Path(__file__).parent
work = here.parents[1] / ".work"
out = work / "translations" / f"{MODEL}-refine.jsonl"


def read(path: Path) -> dict[str, dict]:
    rows = {}
    if path.exists():
        for line in path.read_text(errors="replace").splitlines():
            try:
                d = json.loads(line)
                rows[d["item_id"]] = d
            except (json.JSONDecodeError, KeyError, TypeError):
                pass
    return rows


def one(case: dict, first: dict) -> dict:
    est = ask(ESTIMATE.format(source=case["source"], target=first["output"]), model=MODEL)
    errors = est.text.strip()
    seconds, cost = est.seconds, est.cost_usd or 0
    if errors.upper().startswith("NO ERRORS"):
        output, changed = first["output"], False
    else:
        ref = ask(REFINE.format(source=case["source"], target=first["output"], errors=errors), model=MODEL)
        output, changed = ref.text.strip(), True
        seconds, cost = seconds + ref.seconds, cost + (ref.cost_usd or 0)
    return dict(item_id=case["item_id"], model=MODEL, output=output, errors=errors, changed=changed,
                seconds=round(seconds, 2), cost_usd=round(cost, 5))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    out.parent.mkdir(parents=True, exist_ok=True)
    done = read(out)
    firsts = read(work / "translations" / f"{MODEL}-zeroshot.jsonl")
    cases = [json.loads(l) for l in (work / "herald-lineage" / "cases.jsonl").read_text().splitlines()]
    todo = [c for c in cases if c["item_id"] not in done and c["item_id"] in firsts][: args.limit or None]
    print(f"전체 {len(cases)}건, 처음 번역 {len(firsts)}건, 이미 고침 {len(done)}건, 이번 {len(todo)}건", flush=True)
    lock, counts = threading.Lock(), {"n": 0, "failed": 0}

    def work_one(c: dict) -> None:
        try:
            rec = one(c, firsts[c["item_id"]])
        except (subprocess.SubprocessError, RuntimeError, ValueError, KeyError) as e:
            with lock:
                counts["failed"] += 1
                print(f"{c['item_id']} 실패: {type(e).__name__}", flush=True)
            return
        with lock, out.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            counts["n"] += 1
            print(f"{counts['n']}/{len(todo)} {c['item_id']} 고침 {rec['changed']} {rec['seconds']}s", flush=True)

    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(work_one, todo))
    print(f"끝: 이번 {counts['n']}건, 실패 {counts['failed']}건", flush=True)


if __name__ == "__main__":
    main()
