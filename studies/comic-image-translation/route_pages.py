"""Track B2 (docs/program/PLAN.md 3, 5): translate with opus-mt first and send a page to Claude only
when code flags it. This script makes no model call: it applies the flags to the opus-mt pages
already translated (results/translations/opus-mt/) and measures how many pages would go to Claude
and how the flags line up with the round-2 judge's verdicts on the same pages.

The flags and their limits were written down before this script read any judge verdict
(2026-12-06). A page is flagged when any item:
  F1 empty: is empty or only punctuation;
  F2 english_left: keeps a Latin word of 3 or more letters that is not in the English source as a
     name the earlier episodes kept in Latin letters (page_cases.prior_names_for) and is not a unit
     such as "Ko";
  F3 repeat: repeats one word 3 or more times in a row (the opus-mt loop);
  F4 length: has a Korean-to-English character ratio outside the 5th to 95th percentile of the
     official translation's ratio, measured on the 131 pages that are not evaluation pages;
  F5 name: misses the Korean rendering of a name that the earlier episodes' table has for an
     English name on this page (the table a running series has, page_cases.prior_names_for).
Gate 2 (PLAN.md 5): if more than 80% of pages are flagged, B2 stops for futility.

Output: results/routing.csv (page, flags, judge verdict) and results/routing-summary.md.
Run: uv run python studies/comic-image-translation/route_pages.py
"""
from __future__ import annotations

import csv
import json
import re
import statistics

from page_cases import HERE, RESULTS, TRANSLATIONS, WORK, Page, prior_names_for, selected_pages
from translation_pipeline.comic_pages import bubbles

LATIN = re.compile(r"[A-Za-z]{3,}")
WORD = re.compile(r"\S+")
UNITS = {"ko"}


def ratio(en: str, ko: str) -> float:
    return len(ko.replace(" ", "")) / max(1, len(en.replace(" ", "")))


def length_band() -> tuple[float, float]:
    """5th and 95th percentile of the official item ratio on the pages not used for evaluation."""
    vals = []
    for r in csv.DictReader((HERE / "cases" / "comic-pages.csv").open()):
        if r["selected"] == "1" or r["aligned"] != "1":
            continue
        try:
            en, kr = ([b.text for b in bubbles((WORK / "svg" / r["episode"] / l / f"{r['page']}.svg").read_bytes())]
                      for l in ("en", "kr"))
        except FileNotFoundError:
            continue
        if len(en) != len(kr):
            continue
        vals += [ratio(e, k) for e, k in zip(en, kr) if len(e.replace(" ", "")) >= 10]
    q = statistics.quantiles(vals, n=20)
    return q[0], q[-1]


def flags(p: Page, korean: list[str], band: tuple[float, float]) -> list[str]:
    out = set()
    names = prior_names_for(p)
    latin_ok = {d["ko"].casefold() for d in names if LATIN.fullmatch(d["ko"])} | UNITS
    for e, k in zip(p.en, korean):
        if not re.sub(r"[\W_]+", "", k):
            out.add("F1")
        if any(w.casefold() not in latin_ok for w in LATIN.findall(k)):
            out.add("F2")
        words = WORD.findall(k)
        if any(words[i] == words[i + 1] == words[i + 2] for i in range(len(words) - 2)):
            out.add("F3")
        if len(e.replace(" ", "")) >= 10 and not band[0] <= ratio(e, k) <= band[1]:
            out.add("F4")
    text_en, text_ko = " ".join(p.en).casefold(), " ".join(korean)
    if any(d["en"].casefold() in text_en and d["ko"] not in text_ko for d in names):
        out.add("F5")
    return sorted(out)


def main() -> None:
    band = length_band()
    verdict = {r["page"]: int(r["major_or_worse"]) == 0 for r in csv.DictReader((RESULTS / "judge-detection-r2.csv").open())
               if r["variant"] == "engine:opus-mt" and r["run"] == "1" and not r["error"]}
    rows = []
    for p in selected_pages():
        f = TRANSLATIONS / "opus-mt" / f"{p.page}.json"
        if not f.exists():
            continue
        fl = flags(p, json.loads(f.read_text())["korean"], band)
        rows.append({"episode": p.episode, "page": p.page, "flags": " ".join(fl), "flagged": int(bool(fl)),
                     "judge_pass": "" if p.page not in verdict else int(verdict[p.page])})
    with (RESULTS / "routing.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n = len(rows)
    flagged = sum(r["flagged"] for r in rows)
    judged = [r for r in rows if r["judge_pass"] != ""]
    fail = [r for r in judged if r["judge_pass"] == 0]
    ok = [r for r in judged if r["judge_pass"] == 1]
    per = {k: sum(k in r["flags"].split() for r in rows) for k in ("F1", "F2", "F3", "F4", "F5")}
    lines = [
        "# opus-mt 페이지를 규칙으로 걸러 Claude에 다시 보낼 비율 (트랙 B2)", "",
        "> 상태: 결과", "> 날짜: 2026-12-06", "> 만든 스크립트: `route_pages.py`(모델 호출 없음)", "",
        f"길이 비율 구간(F4)은 평가에 쓰지 않은 페이지의 공식 번역에서 측정한 5\\~95 백분위수 {band[0]:.2f}\\~{band[1]:.2f}입니다.", "",
        "| 값 | 결과 |", "| --- | --- |",
        f"| 규칙에 걸려 Claude로 보낼 페이지 | {flagged}/{n} ({flagged / n:.1%}) |",
        f"| 2회차 판정이 불합격으로 본 페이지 가운데 규칙에 걸린 페이지 | {sum(r['flagged'] for r in fail)}/{len(fail)} |",
        f"| 2회차 판정이 합격으로 본 페이지 가운데 규칙에 걸린 페이지 | {sum(r['flagged'] for r in ok)}/{len(ok)} |",
        *[f"| {k}에 걸린 페이지 | {v}/{n} |" for k, v in per.items()], "",
        "점검 2의 기준(PLAN.md 5절)은 보낼 페이지가 80%를 넘으면 B2를 멈춤(효과 없음)으로 기록하는 것입니다.",
    ]
    (RESULTS / "routing-summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
