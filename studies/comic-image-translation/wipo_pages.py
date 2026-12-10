"""Track C (docs/program/PLAN.md 3, docs/program/c1-sources.md): a second comic, WIPO's
"Let's Draw a Dream" (© WIPO 2020, CC BY 3.0 IGO), 20 pages in an English and a Korean edition
with the same panels. The PDFs have no text layer, so the lettering is read from page images.

Steps:
  render: the 20 pages of each edition to .work/wipo-webtoon/pages/<lang>/NN.jpg at 150 dpi;
  read:   each page's lettering with claude-sonnet-5-5 (the read_bubbles.py prompt, which read
          Pepper&Carrot English at CER 0.291), saved to cases/wipo/<lang>/NN.json.
The Korean read by a model is the reference for the translations, so reading errors enter the
reference; docs/program/c1-sources.md records this limit. On 2026-12-10 the author checked all 20
Korean pages by eye: 17 matched, 3 held a reading error (one missing line, two wrong syllables),
listed in results/wipo-eye-check.md. The three files are corrected (the model's reading is kept as
`items_read`); the ko-en run read the uncorrected Korean as its source.

  translate: the English items with claude-text and claude-image (translate_pages.py prompts,
          claude-opus-5-5), saved to results/translations-wipo/<engine>/NN.json;
  score:  page-level chrF against the Korean edition (score_translations.py's method), written to
          results/wipo-scores.md.

Run: uv run python studies/comic-image-translation/wipo_pages.py render
     uv run python studies/comic-image-translation/wipo_pages.py read [--workers 4]
     uv run python studies/comic-image-translation/wipo_pages.py translate [--workers 4]
     uv run python studies/comic-image-translation/wipo_pages.py score
     uv run python studies/comic-image-translation/wipo_pages.py judge [--workers 4]
  Experiment C2 (ko-en, Korean edition to English, results under results/ko-en/):
     wipo_pages.py fetch                                  the Korean PDF (one request; robots.txt allows /documents/)
     wipo_pages.py render --lang ko                       its 20 pages to .work/wipo-webtoon/pages/ko/
     wipo_pages.py translate --direction ko-en            claude-text and claude-image, Korean to English
     wipo_pages.py judge --direction ko-en --repeat 3     claude-text, claude-image and the official English, r3 prompt
     wipo_pages.py score --direction ko-en
  judge:  question C1, the image-aware judge of experiment B on both translations of the 20 pages,
          written to results/wipo-judge.csv (no text; raw replies under .work/wipo-webtoon/outputs/judge/).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from page_cases import DIRECTIONS, EN_KO, KO_EN, Direction
from read_bubbles import CLAUDE_MODEL, PROMPT, parse_items
from translation_pipeline.claude_cli import ask

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / ".work" / "wipo-webtoon"
PAGES = SRC / "pages"
CASES = HERE / "cases" / "wipo"
LANGS = {"en": "manhwa-en.pdf", "ko": "manhwa-ko.pdf"}
KO_PROMPT = PROMPT.replace("a comic page.", "a Korean comic page.")
# robots.txt (https://www.wipo.int/robots.txt, read in full 2026-12-09) does not disallow /documents/.
PDF_URLS = {"ko": "https://www.wipo.int/documents/d/respect-for-ip/docs-ko-manhwa-2021.pdf",
            "en": "https://www.wipo.int/documents/d/respect-for-ip/docs-en-manhwa-2021.pdf"}
FETCH_TIMEOUT_S = 120  # the Korean PDF is 2.45 MB, the English one 54.9 MB (HEAD, 2026-12-09)


def fetch(langs: list[str]) -> None:
    """Download the edition PDFs that are not on disk yet, one request each (a request a second at most)."""
    SRC.mkdir(parents=True, exist_ok=True)
    for lang in langs:
        path = SRC / LANGS[lang]
        if path.exists():
            print(lang, "이미 있음", path.name)
            continue
        req = urllib.request.Request(PDF_URLS[lang], headers={"User-Agent": "translation-pipeline-research/0.1"})
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT_S) as r:
            path.write_bytes(r.read())
        print(lang, "받음", path.name, path.stat().st_size, "바이트")
        time.sleep(1.0)


def render(langs: list[str] | None = None) -> None:
    for lang, pdf in LANGS.items():
        if langs and lang not in langs:
            continue
        out = PAGES / lang
        out.mkdir(parents=True, exist_ok=True)
        if len(list(out.glob("[0-9][0-9].jpg"))) >= 20:
            print(lang, "이미 20페이지가 있음")
            continue
        subprocess.run(["pdftoppm", "-r", "150", "-jpeg", "-jpegopt", "quality=90", str(SRC / pdf), str(out / "p")], check=True)
        for f in sorted(out.glob("p-*.jpg")):
            f.rename(out / f"{int(f.stem.split('-')[1]):02d}.jpg")
        print(lang, len(list(out.glob("*.jpg"))), "페이지")


def read_one(lang: str, img: Path) -> str:
    out = CASES / lang / f"{img.stem}.json"
    if out.exists():
        return f"{lang} {img.stem} 이미 있음"
    reply = ask(KO_PROMPT if lang == "ko" else PROMPT, model=CLAUDE_MODEL, images={"page.jpg": img})
    items = parse_items(reply.text)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"page": img.stem, "lang": lang, "model": CLAUDE_MODEL, "items": items,
                               "seconds": round(reply.seconds, 1), "cost_usd": reply.cost_usd},
                              ensure_ascii=False, indent=1))
    return f"{lang} {img.stem} {len(items)}개 {reply.seconds:.1f}초"


def read(workers: int) -> None:
    jobs = [(lang, img) for lang in LANGS for img in sorted((PAGES / lang).glob("*.jpg"))]
    with ThreadPoolExecutor(workers) as ex:
        for n, msg in enumerate(ex.map(lambda j: _safe(*j), jobs), 1):
            print(f"{n}/{len(jobs)} {msg}", flush=True)


OUT_T = HERE / "results" / "translations-wipo"


def out_t(d: Direction) -> Path:
    return OUT_T if d is EN_KO else d.results / "translations-wipo"


LIMIT = 0  # --limit: only the first pages (the C2 smoke test)


def page_ids() -> list[str]:
    pages = sorted(f.stem for f in (CASES / "en").glob("*.json"))
    return pages[:LIMIT] if LIMIT else pages


def lang_of(d: Direction) -> tuple[str, str]:
    """Edition folders (cases/wipo/<lang>, pages/<lang>) of the source and the target."""
    return ("en", "ko") if d is EN_KO else ("ko", "en")


def translate_one(engine: str, page: str, d: Direction = EN_KO) -> str:
    from translate_pages import CLAUDE_MODEL as T_MODEL, INTRO, INTRO_KO_EN, TASK, TASK_KO_EN
    from page_cases import json_in
    out = out_t(d) / engine / f"{page}.json"
    if out.exists():
        return f"{engine} {page} 이미 있음"
    src_lang, _ = lang_of(d)
    en = json.loads((CASES / src_lang / f"{page}.json").read_text())["items"]
    intro, task = (INTRO[engine], TASK) if d is EN_KO else (INTRO_KO_EN[engine], TASK_KO_EN)
    prompt = f"{intro}{task}\n\n" + "\n".join(f"{i}. {e}" for i, e in enumerate(en, 1))
    images = {"page.jpg": PAGES / src_lang / f"{page}.jpg"} if engine == "claude-image" else None
    reply = ask(prompt, model=T_MODEL, images=images)
    korean = json_in(reply.text, "[")
    if len(korean) != len(en) or not all(isinstance(k, str) for k in korean):
        raise ValueError(f"항목 수가 다릅니다: 원문 {len(en)}, 번역 {len(korean)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"page": page, "engine": engine, "model": T_MODEL, d.out_key: korean,
                               "seconds": round(reply.seconds, 1), "cost_usd": reply.cost_usd},
                              ensure_ascii=False, indent=1))
    return f"{engine} {page} {reply.seconds:.1f}초"


def translate(workers: int, d: Direction = EN_KO) -> None:
    pages = page_ids()
    jobs = [(e, p) for e in ("claude-text", "claude-image") for p in pages]
    def safe(j):
        try:
            return translate_one(*j, d)
        except Exception as e:
            return f"{j[0]} {j[1]} 실패 {type(e).__name__}: {str(e)[:120]}"
    with ThreadPoolExecutor(workers) as ex:
        for n, msg in enumerate(ex.map(safe, jobs), 1):
            print(f"{n}/{len(jobs)} {msg}", flush=True)


def score(d: Direction = EN_KO) -> None:
    from sacrebleu.metrics import CHRF
    _, ref_lang = lang_of(d)
    flat = lambda items: " ".join(" ".join(t.split()) for t in items)
    pages = sorted(f.stem for f in (CASES / "en").glob("*.json"))
    lines = ["| 엔진 | 페이지 | 말뭉치 chrF |", "| --- | --- | --- |"]
    for engine in ("claude-text", "claude-image"):
        hyp, ref = [], []
        for p in pages:
            f = out_t(d) / engine / f"{p}.json"
            if f.exists():
                hyp.append(flat(json.loads(f.read_text())[d.out_key]))
                ref.append(flat(json.loads((CASES / ref_lang / f"{p}.json").read_text())["items"]))
        if hyp:
            lines.append(f"| {engine} | {len(hyp)} | {CHRF().corpus_score(hyp, [ref]).score:.2f} |")
    head = ["# WIPO 『Let's Draw a Dream』 20페이지 번역의 chrF (트랙 C)", "",
            "> 상태: 결과", "> 만든 스크립트: `wipo_pages.py score`", "",
            "정답은 한국어판을 claude-sonnet-5-5로 읽은 글을 지은이가 페이지 그림과 견줘 세 곳 고친 글이고([`wipo-eye-check.md`](wipo-eye-check.md)), 한국어판이 원문일 수 있습니다"
            "([`c1-sources.md`](../../../docs/program/c1-sources.md)). 페이지 하나를 한 문장 단위로 측정합니다.", ""]
    if d is KO_EN:
        head = ["# WIPO 『Let's Draw a Dream』 20페이지 한국어에서 영어 번역의 chrF (실험 C2)", "",
                "> 상태: 결과", "> 만든 스크립트: `wipo_pages.py score --direction ko-en`", "",
                "정답은 영어판을 claude-sonnet-5-5로 읽은 글입니다. 읽기 오류가 정답에 섞여 있습니다.", ""]
    out = d.results / "wipo-scores.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Notes written by hand under the table (lines starting with "- ") survive a rescore.
    notes = [l for l in out.read_text().splitlines() if l.startswith("- ")] if out.exists() else []
    out.write_text("\n".join(head + lines + ([""] + notes if notes else [])) + "\n")
    print("\n".join(lines))


JUDGE_OUT = HERE / "results" / "wipo-judge.csv"
JUDGE_FIELDS = ["page", "engine", "model", "n_errors", "major_or_worse", "passed", "seconds", "cost_usd", "error"]
JUDGE_FIELDS_KO_EN = ["page", "engine", "run", "model", "n_errors", "major_or_worse", "passed", "seconds", "cost_usd", "error"]
ENGINES_KO_EN = ("claude-text", "claude-image", "official")  # official = the English edition read from the PDF


def judge_one_ko_en(engine: str, page: str, run: int) -> dict:
    """Experiment C2: the claude-r3 prompt (judge_pages.R3_LINES_KO_EN, as for C2-1) on one English
    translation of a Korean WIPO page, with the Korean page as the image. Same pass rule as en-ko."""
    from judge_pages import JUDGES, R3_LINES_KO_EN, ask_for, intro_for, score
    from translation_pipeline.grading import INSTRUCTION, SYSTEM
    d = KO_EN
    model = JUDGES["claude-r3"]
    row = {"page": page, "engine": engine, "run": run, "model": model, **{k: "" for k in JUDGE_FIELDS_KO_EN[4:]}}
    try:
        ko = json.loads((CASES / "ko" / f"{page}.json").read_text())["items"]
        if engine == "official":
            english = json.loads((CASES / "en" / f"{page}.json").read_text())["items"]
        else:
            english = json.loads((out_t(d) / engine / f"{page}.json").read_text())["english"]
        numbered = ("Korean lettering:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(ko, 1))
                    + "\n\nEnglish lettering:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(english, 1)))
        prompt = (f"{INSTRUCTION}\n\n{intro_for(d, 'image')}\n\n{R3_LINES_KO_EN}\n\n{numbered}\n\n{ask_for(d)}")
        reply = ask(prompt, model=model, system=SYSTEM, images={"page.jpg": PAGES / "ko" / f"{page}.jpg"})
        raw = d.raw / "wipo-judge" / f"{page}.{engine}.{run}.txt"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(reply.text)
        got = score(reply.text, None)
        row.update(n_errors=got["n_errors"], major_or_worse=got["major_or_worse"],
                   passed=int(got["major_or_worse"] == 0), seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
    except Exception as e:
        row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
    return row


def judge_ko_en(workers: int, repeat: int) -> None:
    import csv
    pages = page_ids()
    path = KO_EN.results / "wipo-judge.csv"
    done = {}
    if path.exists():
        done = {(r["engine"], r["page"], r["run"]): r for r in csv.DictReader(path.open()) if not r["error"]}
    jobs = [(e, p, run) for run in range(1, repeat + 1) for e in ENGINES_KO_EN for p in pages
            if (e, p, str(run)) not in done]
    print(f"남은 판정 {len(jobs)}회, 동시 {workers}개", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as ex:
        for n, row in enumerate(ex.map(lambda j: judge_one_ko_en(*j), jobs), 1):
            if not row["error"]:
                done[(row["engine"], row["page"], str(row["run"]))] = row
            print(f"{n}/{len(jobs)} {row['engine']} {row['page']} {row['run']} {row['seconds']}초 {row['error']}", flush=True)
            # Rewrite after every row so a stopped run keeps what finished (resumed by the skip above).
            with path.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=JUDGE_FIELDS_KO_EN)
                w.writeheader()
                w.writerows(sorted(done.values(), key=lambda r: (r["engine"], str(r["run"]), r["page"])))
    for run in range(1, repeat + 1):
        verdict = {e: {p for (en, p, ru), r in done.items() if en == e and ru == str(run) and str(r["passed"]) == "1"}
                   for e in ENGINES_KO_EN}
        counted = {e: sum(1 for (en, _, ru) in done if en == e and ru == str(run)) for e in ENGINES_KO_EN}
        print(f"{run}회: " + ", ".join(f"{e} 합격 {len(verdict[e])}/{counted[e]}" for e in ENGINES_KO_EN))


def judge_one(engine: str, page: str) -> dict:
    """Question C1 (docs/program/PLAN.md 3.1): the image-aware judge of experiment B (judge_pages.py,
    claude-sonnet-5-5, page image, GEMBA-MQM categories) on one WIPO translation. There is no name
    table for this comic, so the round-1 prompt is used; passed means no major or critical error."""
    from judge_pages import ASK, INTRO as J_INTRO, JUDGES, score
    from translation_pipeline.grading import INSTRUCTION, SYSTEM
    model = JUDGES["claude"]
    row = {"page": page, "engine": engine, "model": model, **{k: "" for k in JUDGE_FIELDS[3:]}}
    try:
        en = json.loads((CASES / "en" / f"{page}.json").read_text())["items"]
        korean = json.loads((OUT_T / engine / f"{page}.json").read_text())["korean"]
        numbered = ("English lettering:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(en, 1))
                    + "\n\nKorean lettering:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(korean, 1)))
        prompt = f"{INSTRUCTION}\n\n{J_INTRO['image']}\n\n{numbered}\n\n{ASK}"
        reply = ask(prompt, model=model, system=SYSTEM, images={"page.jpg": PAGES / "en" / f"{page}.jpg"})
        raw = SRC / "outputs" / "judge" / f"{page}.{engine}.txt"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(reply.text)
        got = score(reply.text, None)
        row.update(n_errors=got["n_errors"], major_or_worse=got["major_or_worse"],
                   passed=int(got["major_or_worse"] == 0), seconds=f"{reply.seconds:.1f}", cost_usd=reply.cost_usd)
    except Exception as e:  # one failed page should not stop the others; rerun fills it
        row["error"] = f"{type(e).__name__}: {str(e)[:150]}"
    return row


def judge(workers: int) -> None:
    import csv
    from math import comb
    pages = sorted(f.stem for f in (CASES / "en").glob("*.json"))
    done = {}
    if JUDGE_OUT.exists():
        done = {(r["engine"], r["page"]): r for r in csv.DictReader(JUDGE_OUT.open()) if not r["error"]}
    jobs = [(e, p) for e in ("claude-text", "claude-image") for p in pages if (e, p) not in done]
    with ThreadPoolExecutor(workers) as ex:
        for n, row in enumerate(ex.map(lambda j: judge_one(*j), jobs), 1):
            if not row["error"]:
                done[(row["engine"], row["page"])] = row
            print(f"{n}/{len(jobs)} {row['engine']} {row['page']} {row['seconds']}초 {row['error']}", flush=True)
    with JUDGE_OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=JUDGE_FIELDS)
        w.writeheader()
        w.writerows(sorted(done.values(), key=lambda r: (r["engine"], r["page"])))
    passed = {e: {p for (en, p), r in done.items() if en == e and str(r["passed"]) == "1"}
              for e in ("claude-text", "claude-image")}
    both = [p for p in pages if ("claude-text", p) in done and ("claude-image", p) in done]
    for e in passed:
        k, n = len(passed[e] & set(both)), len(both)
        print(f"{e}: 합격 {k}/{n}")
    b = sum(p in passed["claude-text"] and p not in passed["claude-image"] for p in both)
    c = sum(p in passed["claude-image"] and p not in passed["claude-text"] for p in both)
    m = b + c
    pval = min(1.0, 2 * sum(comb(m, i) for i in range(min(b, c) + 1)) / 2 ** m) if m else 1.0
    print(f"McNemar 텍스트만 합격 {b}, 이미지만 합격 {c}, p = {pval:.4f}")


def _safe(lang: str, img: Path) -> str:
    try:
        return read_one(lang, img)
    except Exception as e:  # one failed page should not stop the others; rerun fills it
        return f"{lang} {img.stem} 실패 {type(e).__name__}: {str(e)[:120]}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["fetch", "render", "read", "translate", "score", "judge"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--direction", choices=list(DIRECTIONS), default="en-ko")
    ap.add_argument("--lang", choices=list(LANGS), help="fetch와 render에서 이 판만(기본: 둘 다, fetch는 ko-en이면 ko만)")
    ap.add_argument("--repeat", type=int, default=1, help="ko-en 판정을 같은 날 몇 번")
    ap.add_argument("--limit", type=int, default=0, help="앞의 페이지 몇 개만(translate, judge의 ko-en 예비 시험)")
    a = ap.parse_args()
    LIMIT = a.limit
    d = DIRECTIONS[a.direction]
    if a.step == "judge" and d is KO_EN:
        judge_ko_en(a.workers, a.repeat)
        raise SystemExit
    if a.step == "fetch":
        fetch([a.lang] if a.lang else ["ko"] if d is KO_EN else list(LANGS))
        raise SystemExit
    {"render": lambda: render([a.lang] if a.lang else None), "read": lambda: read(a.workers),
     "translate": lambda: translate(a.workers, d), "score": lambda: score(d), "judge": lambda: judge(a.workers)}[a.step]()
