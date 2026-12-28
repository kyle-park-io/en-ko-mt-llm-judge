"""Build the result viewer (D5): one static page per Pepper&Carrot page with an inserted error, 120 pages.

The degraded item and the judge's flagged items count Korean lines in the Korean edition's own order. A page whose
English and Korean lettering share element ids in the same order (44 of the 120 on 2026-12-10) pairs each English
line with its official Korean line. On the other 76 the Korean edition split, merged or reordered bubbles, so the page
shows two lists ("paired": false): English lines with the engine translations (English order, the engines translated
the English lines one by one) and the official Korean lines in the Korean edition's order.
Each page shows the English page image with a pin per bubble, the judge's three conditions on the degraded
translation (round 2, run 1, claude-sonnet-5-5), the official Korean translation, the degraded line and why it
mismatches the picture (Korean from results/degradations-why-ko.json), four engine translations, and chrF and COMET.

Reads (results and cases are in git; page lettering and images are git-ignored, from fetch_pages.py):
  cases/comic-pages.csv, cases/degradations/<page>.json, results/judge-detection-r2.csv,
  results/translation-scores.csv, results/translations/<engine>/<page>.json, results/degradations-why-ko.json
  .work/comic/svg/<episode>/{en,kr}/<page>.svg, .work/comic/img/<episode>/<page>.jpg
  --kr-img <dir>/<episode>/<page>.jpg: Korean page images for the ink boxes; without them pins use the SVG text region
Writes <out>/index.html, social-card.jpg, data.js, img/, thumb/, icons/, third_party/ (default .work/d5-site, git-ignored).

Usage: uv run python studies/comic-image-translation/viewer/build_viewer.py [--out .work/d5-site] [--comic .work/comic]
       [--kr-img DIR]
       [--pages E01P01,E02P03]
Content: Pepper&Carrot by David Revoy, CC BY 4.0; Korean translation by Jihoon Kim and Shikamaru "initbar" Yamamoto.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
REPO = STUDY.parent.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(HERE))

from lettering_boxes import flow_boxes, ink_boxes, pins_and_boxes, query_boxes  # noqa: E402
from translation_pipeline.comic_pages import align, bubbles  # noqa: E402

ENGINES = [("claude-text", "Claude 텍스트 번역"), ("claude-image", "Claude 이미지 번역"),
           ("qwen-image", "Qwen3-VL-4B 이미지 번역"), ("opus-mt", "opus-mt")]
CONDITIONS = [("text", "대사만 보고 판정"), ("image", "페이지 그림과 함께 판정"), ("blank", "빈 그림과 함께 판정")]
KINDS = {"referent_or_object": "지시 대상", "speaker_or_addressee": "화자와 청자",
         "action_or_state": "행동과 상태", "tone_emotion_or_style": "말투"}
JUDGE = ("claude-r2", "1", "Claude Sonnet 5.5(claude-sonnet-5-5)", "공식 이름 대응표 포함")
CREDIT = "Pepper&Carrot, David Revoy, CC BY 4.0. 한국어 번역 Jihoon Kim, Shikamaru “initbar” Yamamoto."


def build(out: Path, comic: Path, kr_img: Path | None, only: list[str] | None) -> dict:
    work = comic
    pages_csv = {r["page"]: r for r in csv.DictReader(open(STUDY / "cases/comic-pages.csv", encoding="utf-8"))}
    scores = {(r["page"], r["engine"]): r for r in csv.DictReader(open(STUDY / "results/translation-scores.csv", encoding="utf-8"))}
    judge = collections.defaultdict(dict)
    for r in csv.DictReader(open(STUDY / "results/judge-detection-r2.csv", encoding="utf-8")):
        if r["variant"] == "degraded" and r["judge"] == JUDGE[0] and r["run"] == JUDGE[1]:
            judge[r["page"]][r["condition"]] = {"detected": r["detected"], "flagged": r["flagged_items"]}
    why_ko = json.loads((STUDY / "results/degradations-why-ko.json").read_text(encoding="utf-8"))
    names = sorted(p.stem for p in (STUDY / "cases/degradations").glob("*.json"))
    if only:
        names = [n for n in names if n in only]
    for d in ("img", "thumb"):
        (out / d).mkdir(parents=True, exist_ok=True)
    from PIL import Image

    pages, report, unpaired = [], collections.Counter(), []
    for p in names:
        ep = pages_csv[p]["episode"]
        en_svg, kr_svg = work / f"svg/{ep}/en/{p}.svg", work / f"svg/{ep}/kr/{p}.svg"
        en_jpg = work / f"img/{ep}/{p}.jpg"
        en_b, kr_b = bubbles(en_svg.read_bytes()), bubbles(kr_svg.read_bytes())
        pairs = align(en_b, kr_b)
        paired = pairs is not None and [b.id for b in en_b] == [b.id for b in kr_b]
        if not paired:
            unpaired.append(p)
        deg = json.loads((STUDY / f"cases/degradations/{p}.json").read_text(encoding="utf-8"))
        engines = {}
        for e, _ in ENGINES:
            f = STUDY / f"results/translations/{e}/{p}.json"
            if f.exists() and (p, e) in scores:
                engines[e] = {"korean": json.loads(f.read_text(encoding="utf-8"))["korean"],
                              "chrf": scores[(p, e)]["chrf"], "comet": scores[(p, e)]["comet"]}
        im = Image.open(en_jpg)
        w, h = im.size
        ids = [b.id for b in en_b]
        kr = kr_img / ep / f"{p}.jpg" if kr_img else None
        ink = ink_boxes(en_svg, en_jpg, kr) if kr and kr.exists() else {}
        marks, boxes, src = pins_and_boxes(ids, ink, flow_boxes(en_svg, w, h), query_boxes(en_svg, w, h))
        report[src] += 1
        shutil.copy(en_jpg, out / f"img/{p}.jpg")
        th = im.convert("RGB")
        th.thumbnail((96, 132))
        th.save(out / f"thumb/{p}.jpg", quality=82)
        pages.append({"page": p, "episode": ep, "paired": paired,
                      "english": [b.text for b in en_b], "official": [b.text for b in kr_b],
                      "engines": engines,
                      "degradation": {k: deg[k] for k in ("kind", "item", "korean", "why")} | {"why_ko": why_ko[p]},
                      "judge": judge[p], "marks": marks, "boxes": boxes})
    meta = {"engines": ENGINES, "conditions": CONDITIONS, "kinds": KINDS, "credit": CREDIT,
            "judge": JUDGE[2], "judge_prompt": JUDGE[3]}
    (out / "data.js").write_text("window.D5=" + json.dumps({"meta": meta, "pages": pages}, ensure_ascii=False) + ";\n",
                                 encoding="utf-8")
    for name in ("index.html", "social-card.jpg"):
        shutil.copy(HERE / name, out / name)
    for d in ("icons", "third_party"):
        shutil.copytree(HERE / d, out / d, dirs_exist_ok=True)
    return {"pages": len(pages), "pins": dict(report), "unpaired": len(unpaired)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=REPO / ".work/d5-site")
    ap.add_argument("--comic", type=Path, default=REPO / ".work/comic", help="fetch_pages.py output (svg/, img/)")
    ap.add_argument("--kr-img", type=Path, default=REPO / ".work/comic/img-kr")
    ap.add_argument("--pages", help="comma-separated page ids, for a quick build")
    a = ap.parse_args()
    print(json.dumps(build(a.out, a.comic, a.kr_img, a.pages.split(",") if a.pages else None)))


if __name__ == "__main__":
    main()
