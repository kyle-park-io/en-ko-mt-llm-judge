"""Experiment C2 (Korean -> English) summary: writes results/ko-en/summary.md from the C2 CSVs.

  C2-1  Pepper&Carrot 120 pages, claude-r3 judge three times on the same day: pass rate of
        claude-text, claude-image and the official English per run, and the paired exact McNemar
        test of claude-text against claude-image per run (judge-detection-r3.csv).
  C2-2  WIPO 20 pages, the same judge three times: pass rate per engine and run (wipo-judge.csv)
        and corpus chrF against the official English (wipo-scores.md, written by wipo_pages.py score).
  C2-3  the A3 experiment reversed, judged once per condition (judge-detection.csv): the corrected
        detection rate, which does not count a page when the official English judgment already
        flagged the degraded item with a major or critical error, as in summarize.py for en-ko.
  C2-4  the second-model check of the 120 degradations (degradation-checks.csv, check_degradations.py
        --direction ko-en, 4-bit Qwen3-VL-4B, 2026-12-09): how many are plausible from the text alone
        and contradict the page image, as summarize.py counts it for en-ko.

The intervals, the McNemar test and the corrected rate reuse summarize.py so both directions are
counted the same way. A page passes when the judge finds no major or critical error; rows with an
error are left out and counted.

Usage: uv run python studies/comic-image-translation/c2_summary.py
"""
from __future__ import annotations

import csv
from collections import defaultdict

from page_cases import DIRECTIONS
from summarize import mcnemar_exact, wilson

RES = DIRECTIONS["ko-en"].results
TARGETS = ["claude-text", "claude-image", "official"]


def read(name: str) -> tuple[list[dict], int]:
    path = RES / name
    if not path.exists():
        return [], 0
    rows = list(csv.DictReader(path.open()))
    return [r for r in rows if not r["error"]], sum(bool(r["error"]) for r in rows)


def pass_rates(rows: list[dict], key: str, runs_label: str) -> list[str]:
    verdict = defaultdict(dict)  # (target, run) -> page -> passed
    for r in rows:
        verdict[(r[key].removeprefix("engine:"), r["run"])][r["page"]] = r["major_or_worse"] == "0"
    runs = sorted({run for _, run in verdict})
    targets = [t for t in TARGETS if any((t, run) in verdict for run in runs)]
    out = [f"| 번역 | {' | '.join(f'{runs_label} {run}' for run in runs)} |", "| --- |" + " --- |" * len(runs)]
    for t in targets:
        cells = [wilson(sum(verdict[(t, run)].values()), len(verdict[(t, run)])) for run in runs]
        out.append(f"| {t} | {' | '.join(cells)} |")
    out += ["", "같은 페이지를 두 번역이 모두 판정받은 짝으로 센 McNemar 정확 검정입니다"
            "(b: claude-text만 합격, c: claude-image만 합격).", "",
            "| 회 | 짝 수 | b | c | p |", "| --- | --- | --- | --- | --- |"]
    for run in runs:
        a, b_ = verdict.get(("claude-text", run), {}), verdict.get(("claude-image", run), {})
        pages = sorted(set(a) & set(b_))
        b = sum(a[p] and not b_[p] for p in pages)
        c = sum(b_[p] and not a[p] for p in pages)
        out.append(f"| {run} | {len(pages)} | {b} | {c} | {mcnemar_exact(b, c):.4f} |")
    same = defaultdict(list)
    for (t, run), pages in verdict.items():
        for p, v in pages.items():
            same[(t, p)].append(v)
    multi = [v for v in same.values() if len(v) == len(runs)]
    if multi:
        out += ["", f"세 번 모두 판정받은 {len(multi)}건 가운데 {sum(len(set(v)) == 1 for v in multi)}건이 세 번 같은 판정이었습니다."]
    return out


def detection(rows: list[dict]) -> list[str]:
    idx = {(r["judge"], r["page"], r["condition"], r["variant"]): r for r in rows if r["run"] == "1"}
    items = {r["page"]: r["degraded_item"] for r in rows if r["variant"] == "degraded" and r["degraded_item"]}
    out = ["| 판정 | 탐지 기준 | 조건 | 우연 기준선 | 보정 탐지율 |", "| --- | --- | --- | --- | --- |"]
    corrected = {}
    judges = sorted({k[0] for k in idx})
    for j in judges:
        for col, label in (("flagged_items", "모든 심각도"), ("major_items", "주요 이상")):
            for cond in ("text", "image", "blank"):
                hit, base = {}, 0
                for pg, it in items.items():
                    d, o = idx.get((j, pg, cond, "degraded")), idx.get((j, pg, cond, "official"))
                    if d is None or o is None:
                        continue
                    base += it in o[col].split()
                    hit[pg] = int(it in d[col].split() and it not in o[col].split())
                corrected[(j, label, cond)] = hit
                out.append(f"| {j} | {label} | {cond} | {wilson(base, len(hit))} | {wilson(sum(hit.values()), len(hit))} |")
    out += ["", "| 판정 | 탐지 기준 | 견준 조건 | 짝 수 | b | c | p |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for j in judges:
        for label in ("모든 심각도", "주요 이상"):
            for a, b_ in (("text", "image"), ("blank", "image"), ("text", "blank")):
                A, B = corrected[(j, label, a)], corrected[(j, label, b_)]
                pages = sorted(set(A) & set(B))
                b = sum(A[p] and not B[p] for p in pages)
                c = sum(B[p] and not A[p] for p in pages)
                out.append(f"| {j} | {label} | {a} 대 {b_} | {len(pages)} | {b} | {c} | {mcnemar_exact(b, c):.4f} |")
    out += ["", "공식 영어판 페이지의 거짓양성률(주요 이상 오류가 하나라도 붙은 페이지)입니다.", "",
            "| 판정 | 조건 | 거짓양성률 |", "| --- | --- | --- |"]
    for j in judges:
        for cond in ("text", "image", "blank"):
            off = [r for (jj, _, c, v), r in idx.items() if jj == j and c == cond and v == "official"]
            out.append(f"| {j} | {cond} | {wilson(sum(int(r['major_or_worse']) > 0 for r in off), len(off))} |")
    return out


def main() -> None:
    out = ["# 실험 C2 결과 요약(한국어에서 영어)", "",
           "> 상태: 결과", "> 만든 스크립트: `c2_summary.py`. 손으로 고치지 않습니다.", ""]
    r3, r3_err = read("judge-detection-r3.csv")
    out += ["## C2-1 Pepper&Carrot 120페이지, 같은 날 세 번 판정(claude-r3)", "",
            f"오류로 빠진 줄 {r3_err}개.", ""] + pass_rates(r3, "variant", "판정") + [""]
    wipo, wipo_err = read("wipo-judge.csv")
    out += ["## C2-2 WIPO 웹툰 20페이지, 같은 날 세 번 판정", "",
            f"오류로 빠진 줄 {wipo_err}개. chrF는 `wipo-scores.md`에 있습니다.", ""] + pass_rates(wipo, "engine", "판정") + [""]
    det, det_err = read("judge-detection.csv")
    out += ["## C2-3 판정 단계의 페이지 이미지(열화 탐지, 한 번 판정)", "",
            f"오류로 빠진 줄 {det_err}개. 열화는 `make_degradations.py --direction ko-en`이 공식 영어판 페이지마다 "
            "대사 하나를 그림과 어긋나게 바꾼 것입니다. 두 번째 모델의 확인은 C2-4에 있습니다.", ""] + detection(det) + [""]
    checks, _ = read("degradation-checks.csv")
    raw = list(csv.DictReader((RES / "degradation-checks.csv").open())) if checks else []
    chk_err = len({r["page"] for r in raw if r["error"]} - {r["page"] for r in checks})  # pages that failed every try
    if checks:
        valid = [r for r in checks if r["valid"] == "1"]
        out += ["## C2-4 열화 확인(두 번째 모델)", "",
                f"`check_degradations.py --direction ko-en`이 4비트 Qwen3-VL-4B로 열화 {len(checks) + chk_err}건을 확인했고, "
                f"답에서 JSON을 찾지 못한 {chk_err}건은 뺐습니다. 확인한 {len(checks)}건 가운데 “한국어만 보면 맞는 번역이고, "
                f"이미지와는 어긋난다”를 모두 만족한 열화는 {len(valid)}건입니다(텍스트로 맞음 "
                f"{sum(r['text_plausible'] == '1' for r in checks)}건, 이미지와 어긋남 "
                f"{sum(r['image_contradicts'] == '1' for r in checks)}건). 영한 방향의 같은 확인도 113건 가운데 0건이었습니다"
                "(`../summary.md`의 「열화 확인」). 그래서 확인된 열화만 센 보정 탐지율은 내지 않습니다.", ""]
    path = RES / "summary.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
