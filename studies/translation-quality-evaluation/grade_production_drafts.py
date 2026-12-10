"""Grade the production Claude drafts of the herald cases with GEMBA-MQM on Gemini's free tier.

Input (git-ignored): .work/herald-lineage/cases.jsonl
Output: .work/grading/<target>.<model>.jsonl (raw answers and spans; text stays out of git)
        results/<target>-grades.<model>.csv (per post: counts by severity, score, pass, seconds)
        <target> is production-drafts, or with --translations NAME, the engine output NAME.
Resumes: posts already in the jsonl are skipped.
Run: (with GEMINI_API_KEY in the environment for Gemini models; Claude models go through `claude -p`)
     uv run python studies/translation-quality-evaluation/grade_production_drafts.py [--model M] [--limit N]
The main grader is claude-sonnet-5-5 through `claude -p` on the subscription, because both free
Gemini models allow 20 requests a day; Gemini grades a cross-check subset (requester 2026-12-03,
PLAN.md section 0). A model name starting with "claude-" goes through `claude -p`, any other
through Gemini.
"""
import argparse
import csv
import json
import os
import random
import subprocess
import tempfile
import time
from pathlib import Path

from google import genai
from google.genai import errors, types

from translation_pipeline.grading import SYSTEM, contents, flat_prompt, parse, passes, score

# Per-request limit before the pilot measured anything; the pilot's longest call sets the next value.
REQUEST_TIMEOUT_S = 180
MAX_TRIES = 6

here = Path(__file__).parent
work = here.parents[1] / ".work"

ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--model", default="claude-sonnet-5-5")
ap.add_argument("--stop-after-failures", type=int, default=3,
                help="stop when this many posts in a row get no answer (the free models return 503 when busy)")
ap.add_argument("--reparse", action="store_true", help="re-parse the stored answers with the current parser; no new calls")
ap.add_argument("--cases", default="cases.jsonl",
                help="case file under .work/herald-lineage/ (reviewed-cases.jsonl adds the posts a reviewer approved unchanged)")
ap.add_argument("--translations", default="",
                help="grade .work/translations/<name>.jsonl (an engine's output) instead of the production drafts")
args = ap.parse_args()
MODEL = args.model
target = args.translations or "production-drafts"
out_jsonl = work / "grading" / f"{target}.{MODEL}.jsonl"
out_csv = here / "results" / f"{target}-grades.{MODEL}.csv"

cases = [json.loads(l) for l in (work / "herald-lineage" / args.cases).read_text().splitlines()]
if args.translations:  # the engine's output takes the draft's place; source and human status stay
    engine = {r["item_id"]: r["output"] for r in
              map(json.loads, (work / "translations" / f"{args.translations}.jsonl").read_text().splitlines())}
    cases = [dict(c, draft=engine[c["item_id"]]) for c in cases if c["item_id"] in engine]
out_jsonl.parent.mkdir(parents=True, exist_ok=True)
# Only a parsed answer counts as done; a post whose every try failed (503, timeout) is tried again.
done = ({r["item_id"] for r in map(json.loads, out_jsonl.read_text().splitlines()) if r["parsed"]}
        if out_jsonl.exists() else set())
todo = [c for c in cases if c["item_id"] not in done]
if args.reparse:
    recs = [json.loads(l) for l in out_jsonl.read_text().splitlines()]
    for r in recs:
        errs = parse(r["answer"]) if r["answer"] is not None else None
        r.update(parsed=errs is not None, errors=[e.__dict__ for e in errs] if errs else [],
                 score=score(errs) if errs is not None else None, passed=passes(errs) if errs is not None else None)
    out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
    todo = []
if args.limit:
    todo = todo[: args.limit]
CLAUDE = MODEL.startswith("claude-")
# `claude -p` without this user's hooks, CLAUDE.md, memory, tools, skills or MCP servers, from an
# empty folder, so only the grading prompt reaches the model. With MCP servers listed, a two-word
# prompt cost 56,783 input tokens; with --strict-mcp-config, 585 (measured 2026-12-03).
CLAUDE_ENV = {**os.environ, "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
CLAUDE_ARGS = ["claude", "-p", "--setting-sources", "", "--settings", '{"disableAllHooks":true}', "--tools", "",
               "--disable-slash-commands", "--no-session-persistence", "--strict-mcp-config",
               "--model", MODEL, "--system-prompt", SYSTEM, "--output-format", "json"]
BLANK = Path(tempfile.mkdtemp(prefix="grading-"))


def ask_claude(c):
    r = subprocess.run(CLAUDE_ARGS, input=flat_prompt("English", "Korean", c["source"], c["draft"]),
                       capture_output=True, text=True, cwd=BLANK, env=CLAUDE_ENV, timeout=REQUEST_TIMEOUT_S)
    if r.returncode != 0:
        raise RuntimeError(f"claude -p exit {r.returncode}: {(r.stderr or r.stdout)[:200]}")
    d = json.loads(r.stdout)
    if d.get("is_error"):
        raise RuntimeError(f"claude -p error: {str(d.get('result'))[:200]}")
    return d["result"], d.get("total_cost_usd"), d.get("usage", {})


if not CLAUDE and not os.environ.get("GEMINI_API_KEY"):
    raise SystemExit("GEMINI_API_KEY가 없습니다. "
                     "Google AI Studio에서 받은 키를 GEMINI_API_KEY 환경 변수에 넣고 다시 실행합니다. "
                     "Claude 모델(--model claude-*)은 키 없이 claude -p로 실행합니다.")
client = None if CLAUDE else genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                      http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_S * 1000))
config = types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0)
print(f"전체 {len(cases)}건, 이미 채점 {len(done)}건, 이번 {len(todo)}건", flush=True)

day_quota_hit, failed_in_row = False, 0
for n, c in enumerate(todo, 1):
    started, tries, answer, failure, retries = time.monotonic(), 0, None, "", []
    cost_usd, usage = None, {}
    while tries < MAX_TRIES:
        tries += 1
        try:
            if CLAUDE:
                answer, cost_usd, usage = ask_claude(c)
                break
            r = client.models.generate_content(
                model=MODEL, contents=contents("English", "Korean", c["source"], c["draft"]), config=config)
            answer = r.text or ""
            break
        except errors.APIError as e:
            failure = f"{e.code} {str(e)[:200]}"
            retries.append(failure[:120])
            if e.code == 429 and "PerDay" in str(e):
                # A per-day quota (gemini-4-hydrogen free tier: 20 requests per model per project,
                # measured 2026-12-03) resets at midnight Pacific time; retrying only burns time.
                print(f"하루 한도에 걸려 멈춥니다: {str(e)[:300]}", flush=True)
                day_quota_hit = True
                break
            if e.code in (429, 500, 503, 504):
                time.sleep(min(120, 5 * 2 ** tries) + random.random())
                continue
            break
        except Exception as e:  # timeouts and dropped connections
            failure = f"{type(e).__name__} {str(e)[:200]}"
            retries.append(failure[:120])
            time.sleep(10)
    if day_quota_hit:
        break
    failed_in_row = failed_in_row + 1 if answer is None else 0
    seconds = round(time.monotonic() - started, 1)
    errs = parse(answer) if answer is not None else None
    rec = dict(item_id=c["item_id"], status=c["status"], model=MODEL, tries=tries, seconds=seconds,
               answer=answer, failure=failure if answer is None else "", retries=retries,
               api_equivalent_usd=cost_usd, usage=usage,
               parsed=errs is not None,
               errors=[e.__dict__ for e in errs] if errs else [],
               score=score(errs) if errs is not None else None,
               passed=passes(errs) if errs is not None else None)
    with out_jsonl.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{n}/{len(todo)} {c['item_id']} {seconds}s 시도 {tries} "
          f"{'통과' if rec['passed'] else '불합격' if rec['passed'] is False else '꼴 틀림/실패 ' + rec['failure'][:80]}",
          flush=True)
    if failed_in_row >= args.stop_after_failures:
        print(f"{failed_in_row}건 연달아 답을 받지 못해 멈춥니다. 나중에 다시 실행하면 실패한 건부터 잇습니다.", flush=True)
        break

latest = {}
for l in out_jsonl.read_text().splitlines():
    r = json.loads(l)
    latest[r["item_id"]] = r  # a later try of the same post replaces an earlier failure
rows = []
for r in latest.values():
    sev = [e["severity"] for e in r["errors"]]
    rows.append(dict(item_id=r["item_id"], human=r["status"], model=r["model"], parsed=r["parsed"],
                     critical=sev.count("critical"), major=sev.count("major"), minor=sev.count("minor"),
                     score=r["score"], passed=r["passed"], seconds=r["seconds"], tries=r["tries"],
                     api_equivalent_usd=r.get("api_equivalent_usd")))
with out_csv.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
