"""Image pixel cap test for Qwen3-VL-4B (desktop request 2026-12-04, stop_before step; started 2026-12-06).

Why: the 120-page open-model run took about 14.5 h on the GTX 1660 SUPER, and most of a call is
reading about 1,950 visual tokens per page (a blank-image judgment that answers one token still
took about 58 s). This test measures how much a lower cap saves and what it costs in quality.

Written before measuring (skills docs/MEASUREMENT.md 1):
- Claim: capping the page at P pixels cuts the time of one Qwen call by T% while bubble-reading
  CER rises by at most D and the judge's answers on the degraded item stay the same on most pages.
- Metrics: seconds per call (median), visual tokens per page, CER and order-free CER of reading
  (median and the paired difference against full size), and for the image-condition judgment of
  the degraded and the official Korean: detection on the degraded item (any severity, major or
  worse), major-or-worse errors on the official Korean (false alarm), and agreement of these with
  the full-size answer on the same page.
- Baseline: the full-size rows of the 120-page run on the same pages, same model, dtype, prompts
  and machine (results/bubble-reading.csv engine qwen, results/judge-detection.csv judge qwen,
  condition image, run 1). Generation is greedy, so the full-size answer is fixed.
- Caps: 1,048,576, 524,288 and 262,144 pixels (about 1,024, 512 and 256 tokens).
- Sample: 5 pages from each quartile of English lettering length (20 pages), drawn with seed
  20261206. The two pilot pages of 2026-12-04 both sat in the lowest quartile, so this sample is
  stratified by length. 20 pages tell a time ratio apart (per-call times vary little at one size)
  and show whether CER moves by tenths; they do not settle a small CER difference. It is a test
  to pick a cap, not a result on its own.

Writes results/pixel-cap.csv (no text) and raw replies to .work/comic/outputs/pixel-cap/<cap>/.
Rows already written are skipped, so a stopped run resumes.

Usage (desktop): ../../.venv/bin/python pixel_cap_test.py [--pilot] ; ... pixel_cap_test.py --report
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
from collections import defaultdict

from judge_pages import ASK, INTRO, score
from page_cases import DEGRADATIONS, RESULTS, WORK, selected_pages
from read_bubbles import PROMPT, parse_items
from translation_pipeline.grading import INSTRUCTION, SYSTEM
from translation_pipeline.text_metrics import cer, cer_unordered

import json

OUT = RESULTS / "pixel-cap.csv"
CAPS = (1_048_576, 524_288, 262_144)
SEED = 20261206
TASKS = ("read", "judge-degraded", "judge-official")
FIELDS = ["episode", "page", "en_chars", "quartile", "cap", "task", "image_tokens", "seconds", "cer",
          "cer_unordered", "n_errors", "detected", "detected_major", "major_or_worse", "error"]


def sample(per_quartile: int):
    pages = [p for p in selected_pages() if (DEGRADATIONS / f"{p.page}.json").exists()]
    chars = {p.page: len(" ".join(p.en)) for p in pages}
    cuts = statistics.quantiles(sorted(chars.values()), n=4)
    def quartile(n: int) -> int:
        return 1 + sum(n >= c for c in cuts)
    rng = random.Random(SEED)
    picked = []
    for q in (1, 2, 3, 4):
        group = sorted((p for p in pages if quartile(chars[p.page]) == q), key=lambda p: p.page)
        picked += [(p, chars[p.page], q) for p in sorted(rng.sample(group, min(per_quartile, len(group))), key=lambda p: p.page)]
    return picked, cuts


def run(args) -> None:
    import open_models
    picked, cuts = sample(args.per_quartile)
    if args.pilot:
        picked = [x for x in picked if x[2] == 4][:1]
    print(f"사분위 경계(영어 글자 수): {cuts}, 페이지 {len(picked)}개", flush=True)
    done = set()
    if OUT.exists():
        done = {(r["page"], r["cap"], r["task"]) for r in csv.DictReader(OUT.open()) if not r["error"]}
    model = open_models.get("qwen", dtype=args.dtype)
    new_file = not OUT.exists()
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        total = len(picked) * len(args.caps) * len(TASKS)
        n = 0
        for cap in args.caps:
            model.set_max_pixels(cap)
            for p, en_chars, q in picked:
                deg = json.loads((DEGRADATIONS / f"{p.page}.json").read_text())
                for task in TASKS:
                    n += 1
                    if (p.page, str(cap), task) in done:
                        continue
                    row = {k: "" for k in FIELDS} | {"episode": p.episode, "page": p.page, "en_chars": en_chars,
                                                       "quartile": q, "cap": cap, "task": task}
                    raw = WORK / "outputs" / "pixel-cap" / str(cap) / f"{p.page}.{task}.txt"
                    raw.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        if task == "read":
                            reply = model.ask(PROMPT, image=p.image)
                            raw.write_text(reply.text)
                            items = parse_items(reply.text)
                            row.update(cer=f"{cer(p.en, items):.4f}", cer_unordered=f"{cer_unordered(p.en, items):.4f}")
                        else:
                            korean, item = (deg["korean"], deg["item"]) if task == "judge-degraded" else (p.kr, None)
                            prompt = f"{INSTRUCTION}\n\n{INTRO['image']}\n\n{p.numbered(korean)}\n\n{ASK}"
                            reply = model.ask(prompt, system=SYSTEM, image=p.image)
                            raw.write_text(reply.text)
                            s = score(reply.text, item)
                            row.update({k: s[k] for k in ("n_errors", "detected", "detected_major", "major_or_worse")})
                        row.update(seconds=f"{reply.seconds:.1f}")
                    except Exception as e:  # the row keeps the reason; the run goes on
                        row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
                    row["image_tokens"] = model.last_image_tokens
                    w.writerow(row)
                    f.flush()
                    print(f"{n}/{total} {cap} {p.page} {task} 토큰 {row['image_tokens']} {row['seconds']}초 "
                          f"CER {row['cer'] or '-'} {row['error']}", flush=True)


def report() -> None:
    rows = list(csv.DictReader(OUT.open()))
    pages = {r["page"] for r in rows}
    base_read = {r["page"]: r for r in csv.DictReader((RESULTS / "bubble-reading.csv").open())
                 if r["engine"] == "qwen" and r["page"] in pages}
    base_judge = {(r["page"], r["variant"]): r for r in csv.DictReader((RESULTS / "judge-detection.csv").open())
                  if r["judge"] == "qwen" and r["condition"] == "image" and r["run"] == "1" and r["page"] in pages}
    by = defaultdict(list)
    for r in rows:
        by[(r["cap"], r["task"])].append(r)
    med = lambda xs: f"{statistics.median(xs):.3f}" if xs else "-"
    print("| 상한(픽셀) | 일 | 페이지 | 실패 | 시각 토큰 중앙값 | 호출당 초 중앙값 | 기준(원래 크기) 초 중앙값 | 비교 값 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for (cap, task), rs in sorted(by.items(), key=lambda x: (-int(x[0][0]), x[0][1])):
        ok = [r for r in rs if not r["error"]]
        secs = [float(r["seconds"]) for r in ok]
        if task == "read":
            pairs = [(float(r["cer"]), float(base_read[r["page"]]["cer"])) for r in ok
                     if r["page"] in base_read and base_read[r["page"]]["cer"]]
            base_s = [float(base_read[r["page"]]["seconds"]) for r in ok if r["page"] in base_read and base_read[r["page"]]["seconds"]]
            extra = (f"CER 중앙값 {med([a for a, _ in pairs])}(기준 {med([b for _, b in pairs])}), "
                     f"짝지은 차이 중앙값 {med([a - b for a, b in pairs])}, 늘어난 페이지 {sum(a > b for a, b in pairs)}/{len(pairs)}")
        else:
            variant = task.split("-")[1]
            pairs = [(r, base_judge[(r["page"], variant)]) for r in ok
                     if (r["page"], variant) in base_judge and not base_judge[(r["page"], variant)]["error"]]
            base_s = [float(b["seconds"]) for _, b in pairs]
            if variant == "degraded":
                key = "detected_major"
                extra = (f"주요 이상 탐지 {sum(int(r[key]) for r, _ in pairs)}/{len(pairs)}(기준 {sum(int(b[key]) for _, b in pairs)}), "
                         f"같은 답 {sum(r[key] == b[key] for r, b in pairs)}/{len(pairs)}")
            else:
                fa = lambda x: int(int(x["major_or_worse"]) > 0)
                extra = (f"주요 이상 오탐 {sum(fa(r) for r, _ in pairs)}/{len(pairs)}(기준 {sum(fa(b) for _, b in pairs)}), "
                         f"같은 답 {sum(fa(r) == fa(b) for r, b in pairs)}/{len(pairs)}")
        print(f"| {int(cap):,} | {task} | {len(rs)} | {len(rs) - len(ok)} | "
              f"{med([int(r['image_tokens']) for r in ok])} | {med(secs)} | {med(base_s)} | {extra} |")
    # Paired time totals: only calls with a time on both sides (a format failure leaves seconds empty).
    def base_row(r):
        if r["task"] == "read":
            return base_read.get(r["page"])
        return base_judge.get((r["page"], r["task"].split("-")[1]))
    print()
    for cap in sorted({int(c) for c, _ in by}, reverse=True):
        parts, new_all, base_all = [], 0.0, 0.0
        for task in TASKS:
            pairs = [(float(r["seconds"]), float(b["seconds"])) for r in by[(str(cap), task)]
                     if r["seconds"] and (b := base_row(r)) and b.get("seconds") and not b.get("error")]
            new, base = sum(a for a, _ in pairs), sum(b for _, b in pairs)
            new_all, base_all = new_all + new, base_all + base
            parts.append(f"{task} {new:.0f}/{base:.0f}초({new / base:.2f}배)")
        print(f"{cap:,}: 짝지은 호출 시간 합 {new_all:.0f}초, 원래 크기 {base_all:.0f}초, "
              f"{1 - new_all / base_all:.1%} 줄어듦 | " + ", ".join(parts))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--caps", default=",".join(map(str, CAPS)))
    ap.add_argument("--per-quartile", type=int, default=5)
    ap.add_argument("--pilot", action="store_true", help="가장 긴 사분위의 한 페이지만, 상한마다(끝 시각 계산용)")
    ap.add_argument("--dtype", default="float16")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    args.caps = [int(c) for c in args.caps.split(",")]
    if args.report:
        return report()
    run(args)


if __name__ == "__main__":
    main()
