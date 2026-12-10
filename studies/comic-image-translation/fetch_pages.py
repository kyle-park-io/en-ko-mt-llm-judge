"""Fetch Pepper&Carrot English and Korean page lettering (SVG) and English page images (JPG).

PLAN.md sections 4 and 8. Source: https://www.peppercarrot.com/0_sources/ (robots.txt on
2026-12-03 disallowed only /cache/, /extras/temp/ and index-maintainance.html). One request
per second, files already on disk are not fetched again, so a stopped run resumes.

Writes:
  .work/comic/svg/<episode>/<lang>/<page>.svg, .work/comic/img/<episode>/<page>.jpg (git-ignored)
  studies/comic-image-translation/cases/comic-pages.csv (page list, counts, selection; no text)

Usage: uv run python studies/comic-image-translation/fetch_pages.py [--sample 120] [--seed 20261203]
Content: Pepper&Carrot by David Revoy, CC BY 4.0; Korean translation by Jihoon Kim and
Shikamaru "initbar" Yamamoto (langs.json, kr).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from translation_pipeline.comic_pages import align, bubbles

BASE = "https://www.peppercarrot.com/0_sources"
ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".work" / "comic"
CASES = Path(__file__).resolve().parent / "cases" / "comic-pages.csv"
HEADERS = {"User-Agent": "translation-pipeline-research/0.1"}
# One page SVG is about 15 KB and one low-res JPG about 440 KB (2026-12-03 E01P01); 30 s is
# far above either on a home line. Not measured under load.
REQUEST_TIMEOUT_S = 30
GAP_S = 1.0
_last = 0.0


# Episode end pages carry the patron list and production notes instead of a scene: 25 of the
# first 120 pages picked on 2026-12-03 were such pages. A page whose English lettering names
# one of these is left out.
CREDIT_MARKS = ("patreon", "open-source", "krita", "creative commons", "licen")


def is_credits(en) -> bool:
    text = " ".join(b.text for b in en).casefold()
    return any(m in text for m in CREDIT_MARKS)


def get(url: str) -> bytes | None:
    """Body, or None on 404. Other failures raise so the run stops with the reason."""
    global _last
    wait = GAP_S - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    _last = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=REQUEST_TIMEOUT_S) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def cached(path: Path, url: str) -> bytes | None:
    if path.exists():
        return path.read_bytes()
    body = get(url)
    if body is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return body


def fetch_kr_images() -> None:
    """Experiment C2 (ko-en): the Korean edition's page images of the selected pages, the source images of
    the image conditions. One request per second; pages already on disk are not fetched again. The
    same low-res naming as the English images with the kr_ prefix (robots.txt of 2026-12-09 allows it)."""
    rows = [r for r in csv.DictReader(CASES.open()) if r["selected"] == "1"]
    missing = []
    for n, r in enumerate(rows, 1):
        url = f"{BASE}/{r['episode']}/low-res/kr_Pepper-and-Carrot_by-David-Revoy_{r['page']}.jpg"
        if cached(WORK / "img-kr" / r["episode"] / f"{r['page']}.jpg", url) is None:
            missing.append(url)
            print(f"한국어판 이미지가 없습니다: {url}")
        print(f"\r{n}/{len(rows)} {r['page']}", end="", flush=True)
    print(f"\n한국어판 이미지 {len(rows) - len(missing)}/{len(rows)}개, 없는 것 {len(missing)}개")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--kr-images", action="store_true", help="C2: 고른 120페이지의 한국어판 이미지만 받고 끝냄")
    args = ap.parse_args()
    if args.kr_images:
        return fetch_kr_images()

    episodes = json.loads(cached(WORK / "episodes.json", f"{BASE}/episodes.json") or b"[]")
    if not episodes:
        sys.exit("episodes.json을 받지 못했습니다. 주소를 브라우저로 열어 확인한 뒤 다시 실행합니다.")
    rows = []
    for ep in episodes:
        name, langs = ep["name"], set(ep.get("translated_languages", []))
        if not {"en", "kr"} <= langs:
            continue
        num = name[2:4]
        for p in range(1, int(ep["total_pages"]) + 1):
            page = f"E{num}P{p:02d}"
            svg = {
                lang: cached(WORK / "svg" / name / lang / f"{page}.svg", f"{BASE}/{name}/lang/{lang}/{page}.svg")
                for lang in ("en", "kr")
            }
            en, kr = (bubbles(svg[l]) if svg[l] else [] for l in ("en", "kr"))
            pairs = align(en, kr) if en and kr else None
            rows.append({"episode": name, "page": page, "bubbles_en": len(en), "bubbles_kr": len(kr),
                         "aligned": int(pairs is not None), "credits": int(is_credits(en)),
                         "usable": int(bool(en) and bool(kr) and not is_credits(en)),
                         "chars_en": sum(len(b.text) for b in en), "selected": 0})
            print(f"\r페이지 {len(rows)}개 읽음 ({page})", end="", flush=True)
    print()

    # Translators split and merge lettering elements, so only 71 of 254 pages keep the same
    # element ids in both languages (2026-12-03). The experiments number the English and the
    # Korean items separately and need no pairing, so every page with lettering in both is usable.
    # Spread the sample across episodes: shuffle each episode's usable pages, then take
    # one page per episode in turn until the sample is full.
    rng = random.Random(args.seed)
    pools: dict[str, list[dict]] = {}
    for r in rows:
        if r["usable"]:
            pools.setdefault(r["episode"], []).append(r)
    for pool in pools.values():
        rng.shuffle(pool)
    picked: list[dict] = []
    while len(picked) < args.sample and any(pools.values()):
        for pool in pools.values():
            if pool and len(picked) < args.sample:
                picked.append(pool.pop())
    for r in picked:
        r["selected"] = 1
        url = f"{BASE}/{r['episode']}/low-res/en_Pepper-and-Carrot_by-David-Revoy_{r['page']}.jpg"
        if cached(WORK / "img" / r["episode"] / f"{r['page']}.jpg", url) is None:
            r["selected"] = 0
            print(f"이미지가 없어 뺐습니다: {url}")

    CASES.parent.mkdir(parents=True, exist_ok=True)
    with CASES.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    aligned = sum(r["aligned"] for r in rows)
    usable = sum(r["usable"] for r in rows)
    credits = sum(r["credits"] for r in rows)
    chosen = sum(r["selected"] for r in rows)
    print(f"페이지 {len(rows)}개, 후원과 제작 정보 페이지 {credits}개, 두 언어 모두 글이 있고 정보 페이지가 아닌 페이지 {usable}개"
          f"(그 가운데 요소 id까지 같은 페이지 {aligned}개), "
          f"고른 페이지 {chosen}개. 목록: {CASES.relative_to(ROOT)}")
    if chosen < args.sample:
        print(f"고른 페이지가 계획한 {args.sample}개보다 적습니다. PLAN.md 5.4절의 시험 규모를 다시 계산합니다.")


if __name__ == "__main__":
    main()
