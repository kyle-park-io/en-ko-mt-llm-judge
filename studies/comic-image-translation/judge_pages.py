"""Experiment A, step 2 (PLAN.md 5.1, 5.2): judge each page's Korean with and without the page image.

Conditions after Kimura and Suzuki (WMT 2026): text (no image, TOJ), image (the page, IAJ) and
blank (a white image of the same size, IAJ-blank). Each page is judged twice per condition:
once with the degraded Korean from make_degradations.py and once with the official Korean.
The error categories and severities are GEMBA-MQM's (grading.INSTRUCTION); the answer is JSON
with the item number so detection is scored in code: detected when an error sits on the
degraded item, false alarm when the official Korean gets a major or critical error.

Judges: claude (claude -p, claude-sonnet-5-5; --workers sends that many calls at once) and qwen
(Qwen3-VL-4B in 4 bits on the desktop GPU, open_models.py, one call at a time).

Writes results/judge-detection.csv (no text) and raw replies to .work/comic/outputs/judge/.

Usage: uv run python studies/comic-image-translation/judge_pages.py --judge claude [--limit 20] [--repeat 1] [--workers 4]
       experiment B: ... judge_pages.py --judge claude --translations opus-mt,claude-text,claude-image
       desktop: ... judge_pages.py --judge qwen [--dtype bfloat16]
"""

from __future__ import annotations

import argparse
import csv
import json
import struct
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

from page_cases import (DEGRADATIONS, DIRECTIONS, EN_KO, KO_EN, RESULTS, TRANSLATIONS, WORK, Direction, json_in,
                        names_for, selected_pages)
from translation_pipeline.claude_cli import ask
from translation_pipeline.grading import INSTRUCTION, SYSTEM

JUDGES = {"claude": "claude-sonnet-5-5", "claude-r2": "claude-sonnet-5-5", "claude-r3": "claude-sonnet-5-5",
          "qwen": "Qwen/Qwen3-VL-4B-Instruct"}
# Round 2 (PLAN.md 10, results/false-alarms.md): 18 of 30 sampled major errors on the official
# Korean came from localized names and from comparing items by number. claude-r2 adds the
# episode's name table (cases/names.json) and two lines, and writes its own file.
R2_FILE = RESULTS / "judge-detection-r2.csv"
R2_LINES = ("The Korean is an official localization. Names, currency, titles and sound effects rendered for "
            "Korean readers, including names translated by meaning, are not errors when they follow the name "
            "table below. Translators split, merge and reorder items, so first match each Korean item to the "
            "English it translates by meaning, not by number, and judge it against that English.")
OUT = RESULTS / "judge-detection.csv"
RAW = WORK / "outputs"  # raw replies, moved by set_direction for ko-en
# Round 3 (docs/program/PLAN.md 9.3): the round-2 prompt without the official name table, so a name
# rendered differently from the official edition is not graded as an error by construction.
R3_FILE = RESULTS / "judge-detection-r3.csv"
R3_LINES = ("Names may be rendered by sound or translated by meaning; either is not an error. A name is an "
            "error only when it changes who or what is meant, or when the same name is rendered differently "
            "within the page. Translators split, merge and reorder items, so first match each Korean item to the "
            "English it translates by meaning, not by number, and judge it against that English.")
FIELDS = ["episode", "page", "judge", "model", "condition", "variant", "run", "degraded_item", "n_errors",
          "flagged_items", "major_items", "detected", "detected_major", "major_or_worse", "seconds", "cost_usd", "error"]
INTRO = {
    "text": "Below are the English lettering of one comic page and its Korean translation, each numbered in reading order (the Korean may split or merge items).",
    "image": "Open page.jpg, the comic page these texts are lettered on, and use what it shows as context. "
             "Below are its English lettering and the Korean translation, each numbered in reading order (the Korean may split or merge items).",
}
INTRO["blank"] = INTRO["image"]
ASK = ("Report every error in the Korean. Reply with a JSON array and nothing else; each error is "
       '{"item": <Korean item number>, "category": "<category/subcategory>", "severity": "critical|major|minor", '
       '"span": "<the Korean words>"}. Reply [] if there is no error.')
# Experiment C2 (ko-en): the same prompts with the two languages swapped. The page image is the
# Korean edition's page (the source). en-ko keeps the constants above byte for byte.
INTRO_KO_EN = {
    "text": "Below are the Korean lettering of one comic page and its English translation, each numbered in reading order (the English may split or merge items).",
    "image": "Open page.jpg, the comic page these texts are lettered on, and use what it shows as context. "
             "Below are its Korean lettering and the English translation, each numbered in reading order (the English may split or merge items).",
}
INTRO_KO_EN["blank"] = INTRO_KO_EN["image"]
ASK_KO_EN = ("Report every error in the English. Reply with a JSON array and nothing else; each error is "
             '{"item": <English item number>, "category": "<category/subcategory>", "severity": "critical|major|minor", '
             '"span": "<the English words>"}. Reply [] if there is no error.')
R3_LINES_KO_EN = ("Names may be rendered by sound or translated by meaning; either is not an error. A name is an "
                  "error only when it changes who or what is meant, or when the same name is rendered differently "
                  "within the page. Translators split, merge and reorder items, so first match each English item to the "
                  "Korean it translates by meaning, not by number, and judge it against that Korean.")


def intro_for(direction: Direction, condition: str) -> str:
    return (INTRO if direction.key == "en-ko" else INTRO_KO_EN)[condition]


def ask_for(direction: Direction) -> str:
    return ASK if direction.key == "en-ko" else ASK_KO_EN


def r3_lines_for(direction: Direction) -> str:
    return R3_LINES if direction.key == "en-ko" else R3_LINES_KO_EN


def set_direction(direction: Direction) -> None:
    """Point the output files at the direction's results folder (ko-en: results/ko-en/)."""
    global OUT, R2_FILE, R3_FILE, RAW
    OUT, R2_FILE, R3_FILE = (direction.results / n for n in ("judge-detection.csv", "judge-detection-r2.csv", "judge-detection-r3.csv"))
    RAW = direction.raw


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Width and height from the first SOF marker of a baseline or progressive JPEG."""
    i = 2
    while i < len(data):
        marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + length
    raise ValueError("JPEG 크기를 찾지 못했습니다")


def white_png(w: int, h: int) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    rows = b"".join(b"\x00" + b"\xff" * (3 * w) for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def blank_of(image, directory=None):
    """A white PNG the size of the page (the IAJ-blank condition), made once per page."""
    path = (directory or WORK / "blank") / f"{image.stem}.png"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(white_png(*jpeg_size(image.read_bytes())))
    return path


def score(reply: str, degraded_item) -> dict:
    """Detection counts an error of any severity on the degraded item; detected_major only a major
    or critical one. The pilot (2026-12-04) found the three conditions equal on the first and apart
    on the severity they gave the same item, so both are kept."""
    errors = json_in(reply, "[")
    def item_of(e):
        return int(e["item"]) if str(e.get("item", "")).isdigit() else None
    severe = [e for e in errors if str(e.get("severity", "")).lower() in ("major", "critical")]
    items = sorted({i for i in map(item_of, errors) if i is not None})
    major_items = sorted({i for i in map(item_of, severe) if i is not None})
    out = {"n_errors": len(errors), "flagged_items": " ".join(map(str, items)),
           "major_items": " ".join(map(str, major_items)), "major_or_worse": len(severe),
           "detected": "", "detected_major": ""}
    if degraded_item not in (None, ""):
        out["detected"] = int(int(degraded_item) in items)
        out["detected_major"] = int(int(degraded_item) in major_items)
    return out


def rescore(judge: str) -> None:
    """Recompute the score columns of every row from the saved replies."""
    old = list(csv.DictReader(OUT.open()))
    for r in old:
        raw = RAW / "judge" / r["judge"] / f"{r['page']}.{r['variant']}.{r['condition']}.{r['run']}.txt"
        if raw.exists():
            try:
                r.update(score(raw.read_text(), r["degraded_item"]), error="")
            except Exception as e:
                r["error"] = f"{type(e).__name__}: {str(e)[:150]}"
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in old)
    print(f"{len(old)}줄을 저장된 답으로 다시 채점했습니다")


def name_table(p) -> str:
    """The episode's localized names that occur in this page's English lettering."""
    rows = [f"- {d['en']} -> {d['ko']}" for d in names_for(p)]
    return "Name table (English -> official Korean):\n" + ("\n".join(rows) if rows else "- (no names on this page)")


def tasks_for(pages, args, done) -> list[dict]:
    """Every judgment still to make: page, variant (degraded, official or engine:<name>), condition, run."""
    d = DIRECTIONS[getattr(args, "direction", "en-ko")]
    out = []
    for n, p in enumerate(pages, 1):
        if args.translations:
            # Experiment B: grade each engine's Korean with the image-aware judge only (PLAN.md 8).
            deg, sets, conditions = {"item": ""}, [], ("image",)
            for engine in args.translations.split(","):
                tf = d.translations / engine / f"{p.page}.json"
                if engine == "official":  # the official target edition, graded like an engine
                    sets.append(("engine:official", p.official_items(d)))
                elif tf.exists():
                    sets.append((f"engine:{engine}", json.loads(tf.read_text())[d.out_key]))
                else:
                    print(f"{p.page}: {engine} 번역이 없어 건너뜁니다(translate_pages.py 먼저)")
        else:
            deg_file = d.degradations / f"{p.page}.json"
            if not deg_file.exists():
                print(f"{p.page}: 열화가 없어 건너뜁니다(make_degradations.py 먼저)")
                continue
            deg = json.loads(deg_file.read_text())
            sets, conditions = [("degraded", deg[d.out_key]), ("official", p.official_items(d))], ("text", "image", "blank")
        for variant, korean in sets:
            for condition in conditions:
                for run in range(1, args.repeat + 1):
                    if (p.page, args.judge, condition, variant, str(run)) not in done:
                        out.append({"n": n, "page": p, "variant": variant, "korean": korean, "condition": condition,
                                    "run": run, "item": deg["item"] if variant == "degraded" else ""})
    return out


def judge_one(t: dict, args, model: str) -> dict:
    p, variant, condition, run = t["page"], t["variant"], t["condition"], t["run"]
    d = DIRECTIONS[getattr(args, "direction", "en-ko")]
    intro, ask_text, r3_lines = intro_for(d, condition), ask_for(d), r3_lines_for(d)
    row = {"episode": p.episode, "page": p.page, "judge": args.judge, "model": model,
           "condition": condition, "variant": variant, "run": run, "degraded_item": t["item"],
           **{k: "" for k in ("n_errors", "flagged_items", "major_items", "detected", "detected_major",
                              "major_or_worse", "seconds", "cost_usd", "error")}}
    src_image = p.source_image(d)
    image = src_image if condition == "image" else blank_of(src_image, d.blank_dir) if condition == "blank" else None
    numbered = p.numbered(t["korean"], d)  # t["korean"] holds the target-language items of either direction
    prompt = f"{INSTRUCTION}\n\n{intro}\n\n{numbered}\n\n{ask_text}"
    if args.judge.endswith("-r2"):
        prompt = f"{INSTRUCTION}\n\n{intro}\n\n{R2_LINES}\n\n{name_table(p)}\n\n{numbered}\n\n{ask_text}"
    elif args.judge.endswith("-r3"):
        prompt = f"{INSTRUCTION}\n\n{intro}\n\n{r3_lines}\n\n{numbered}\n\n{ask_text}"
    try:
        if args.judge == "qwen":
            import open_models
            reply = open_models.get("qwen", dtype=args.dtype).ask(prompt, system=SYSTEM, image=image)
        else:
            reply = ask(prompt, model=model, system=SYSTEM, images={"page.jpg": image} if image else None)
        raw = RAW / "judge" / args.judge / f"{p.page}.{variant}.{condition}.{run}.txt"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(reply.text)
        row.update(seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
        row.update(score(reply.text, t["item"] if variant == "degraded" else None))
    except Exception as e:
        row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", choices=list(JUDGES), required=True)
    ap.add_argument("--rescore", action="store_true", help="저장된 답으로 점수 열만 다시 계산")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--translations", default="", help="실험 B: 이 엔진들의 번역을 이미지 판정으로 매김(쉼표로 구분)")
    ap.add_argument("--repeat", type=int, default=1, help="조건마다 같은 판정을 몇 번(예비 시험은 3)")
    ap.add_argument("--workers", type=int, default=1,
                    help="claude 판정을 동시에 몇 개 보낼지. 2026-12-04 본 시험은 1개씩 보내 판정 900회에 1시간 57분이 들었다(실험 A 600회 72분, 실험 B 300회 45분)")
    ap.add_argument("--dtype", default="float16", help="Qwen3-VL 계산 자료형(float16 답이 비거나 깨지면 bfloat16)")
    ap.add_argument("--direction", choices=list(DIRECTIONS), default="en-ko",
                    help="en-ko: 원래 연구. ko-en: C2(한국어판이 원문, 공식 영어판이 정답). 결과는 results/ko-en/ 아래에 따로 씀")
    ap.add_argument("--out", default="", help="결과 CSV 파일 이름(results/ 아래). 다른 컴퓨터가 같은 파일에 쓰는 동안 따로 둘 때")
    args = ap.parse_args()
    global OUT
    d = DIRECTIONS[args.direction]
    if d is KO_EN:
        if args.judge not in ("claude", "claude-r3"):
            ap.error("ko-en은 claude와 claude-r3만 지원합니다(이름 대응표와 Qwen 판정은 영한 방향 자료)")
        set_direction(d)
    if args.judge.endswith("-r2"):
        OUT = R2_FILE
    if args.judge.endswith("-r3"):
        OUT = R3_FILE
    if args.out:
        OUT = d.results / args.out
    if args.rescore:
        return rescore(args.judge)
    if args.judge == "qwen" and args.workers != 1:
        ap.error("qwen은 GPU 하나에서 한 번에 하나씩 실행합니다(--workers 1)")
    model = JUDGES[args.judge]
    done = set()
    if OUT.exists():
        done = {(r["page"], r["judge"], r["condition"], r["variant"], r["run"])
                for r in csv.DictReader(OUT.open()) if not r["error"]}
    new_file = not OUT.exists()
    pages = selected_pages(args.limit)
    todo = tasks_for(pages, args, done)
    print(f"남은 판정 {len(todo)}회, 동시 {args.workers}개", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()

        def run(t):
            row = judge_one(t, args, model)
            with lock:
                w.writerow(row)
                f.flush()
                print(f"{t['n']}/{len(pages)} {row['page']} {row['variant']} {row['condition']} {row['run']} "
                      f"찾음 {row['detected'] if row['detected'] != '' else '-'} {row['seconds']}초 {row['error']}",
                      flush=True)

        if args.workers == 1:
            for t in todo:
                run(t)
        else:
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                list(pool.map(run, todo))


if __name__ == "__main__":
    main()
