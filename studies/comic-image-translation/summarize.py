"""Summarize the result CSVs into results/summary.md (PLAN.md 5.1, 5.2). Standard library only.

- Experiment A: detection rate per judge and condition (degraded Korean, an error on the
  degraded item), false-alarm rate (official Korean with a major or critical error), Wilson
  95% intervals, and exact McNemar tests on the pages both conditions judged.
- Experiment B: pass rate (no major or critical error) under the image-aware judge per engine,
  and chrF and COMET against the official Korean when score_translations.py has run.
- Experiment C: CER per engine.
Run 1 of each condition is used; repeats only feed the agreement line.

Usage: uv run python studies/comic-image-translation/summarize.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"


def rows(name: str) -> list[dict]:
    path = RES / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def wilson(k: int, n: int) -> str:
    if n == 0:
        return "-"
    p, z = k / n, 1.96
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"{100 * p:.1f}% ({k}/{n}, 95% 구간 {100 * (centre - half):.1f}\\~{100 * (centre + half):.1f}%)"


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p from the discordant pairs b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main() -> None:
    out = ["# 만화 이미지 연구 결과 요약", "",
           "`summarize.py`가 `results/`의 CSV로 만든 파일입니다. 손으로 고치지 않습니다.", ""]

    judge = [r for f in sorted(RES.glob("judge-detection*.csv")) for r in rows(f.name) if not r["error"]]
    first = [r for r in judge if r["run"] == "1"]
    if first:
        out += ["## 실험 A: 열화 탐지와 거짓양성", "",
                "판정 모델과 조건마다 열화를 넣은 번역의 탐지율과 공식 번역의 거짓양성률입니다.", "",
                "탐지율(모든 심각도)은 열화한 항목에 오류가 하나라도 붙은 비율이고, 탐지율(주요 이상)은 주요나 중대 오류가 붙은 비율입니다.", "",
                "| 판정 | 조건 | 탐지율(모든 심각도) | 탐지율(주요 이상) | 거짓양성률(주요 이상 오류) | 페이지당 오류로 표시한 항목 수 평균 |",
                "| --- | --- | --- | --- | --- | --- |"]
        by = defaultdict(list)
        for r in first:
            by[(r["judge"], r["condition"], r["variant"])].append(r)
        for (j, cond) in sorted({(k[0], k[1]) for k in by if k[2] in ("degraded", "official")}):
            deg, off = by.get((j, cond, "degraded"), []), by.get((j, cond, "official"), [])
            flagged = [len(r["flagged_items"].split()) for r in deg + off]
            dm = [r for r in deg if r.get("detected_major", "") != ""]
            out.append(f"| {j} | {cond} | {wilson(sum(int(r['detected']) for r in deg), len(deg))} | "
                       f"{wilson(sum(int(r['detected_major']) for r in dm), len(dm))} | "
                       f"{wilson(sum(int(r['major_or_worse']) > 0 for r in off), len(off))} | "
                       f"{statistics.mean(flagged):.2f} |" if flagged else f"| {j} | {cond} | - | - | - | - |")
        out += ["", "같은 페이지를 두 조건이 모두 판정한 짝으로 센 McNemar 정확 검정입니다(b: 앞 조건만 찾음, c: 뒤 조건만 찾음).", "",
                "| 판정 | 탐지 기준 | 견준 조건 | 짝 수 | b | c | p |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for j in sorted({k[0] for k in by}):
            for col, label in (("detected", "모든 심각도"), ("detected_major", "주요 이상")):
                got = {c: {r["page"]: int(r[col]) for r in by.get((j, c, "degraded"), []) if r.get(col, "") != ""}
                       for c in ("text", "image", "blank")}
                for a, b_ in (("text", "image"), ("blank", "image"), ("text", "blank")):
                    pages = sorted(set(got[a]) & set(got[b_]))
                    b = sum(got[a][p] and not got[b_][p] for p in pages)
                    c = sum(got[b_][p] and not got[a][p] for p in pages)
                    out.append(f"| {j} | {label} | {a} 대 {b_} | {len(pages)} | {b} | {c} | {mcnemar_exact(b, c):.4f} |")
        # A judge that already flags the degraded item on the official Korean finds it "for free".
        # Counting only pages where the official Korean's judgment did not flag that item
        # removes that base rate (results/false-alarms.md, 2026-12-04).
        items = {f.stem: str(json.loads(f.read_text())["item"]) for f in (HERE / "cases" / "degradations").glob("*.json")}
        idx = {(r["judge"], r["page"], r["condition"], r["variant"]): r for r in first}
        out += ["", "공식 번역의 판정에서 같은 항목이 이미 걸린 페이지는 열화를 찾은 것으로 세지 않은 보정 탐지율입니다. "
                "공식 번역에서 같은 항목이 걸린 비율이 우연 기준선입니다.", "",
                "| 판정 | 탐지 기준 | 조건 | 우연 기준선 | 보정 탐지율 |", "| --- | --- | --- | --- | --- |"]
        corrected = {}
        for j in sorted({k[0] for k in by}):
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
        for j in sorted({k[0] for k in by}):
            for label in ("모든 심각도", "주요 이상"):
                for a, b_ in (("text", "image"), ("blank", "image"), ("text", "blank")):
                    A, B = corrected[(j, label, a)], corrected[(j, label, b_)]
                    pages = sorted(set(A) & set(B))
                    b = sum(A[p] and not B[p] for p in pages)
                    c = sum(B[p] and not A[p] for p in pages)
                    out.append(f"| {j} | {label} | {a} 대 {b_} | {len(pages)} | {b} | {c} | {mcnemar_exact(b, c):.4f} |")
        reps = defaultdict(list)
        for r in judge:
            if r["variant"] == "degraded":
                reps[(r["judge"], r["condition"], r["page"])].append(r["detected"])
        multi = [v for v in reps.values() if len(v) > 1]
        if multi:
            same = sum(len(set(v)) == 1 for v in multi)
            out += ["", f"반복 일치: 같은 판정을 여러 번 한 {len(multi)}건 가운데 {same}건이 매번 같은 탐지 결과였습니다."]
        out.append("")

    checks = {r["page"]: r for r in rows("degradation-checks.csv") if not r["error"]}
    if checks and first:
        valid = {p for p, r in checks.items() if r["valid"] == "1"}
        out += ["## 열화 확인", "",
                f"두 번째 모델이 확인한 열화 {len(checks)}건 가운데 {len(valid)}건이 “영어만 보면 맞는 번역이고, 이미지와는 어긋난다”를 "
                f"모두 만족했습니다(텍스트로 맞음 {sum(r['text_plausible'] == '1' for r in checks.values())}건, "
                f"이미지와 어긋남 {sum(r['image_contradicts'] == '1' for r in checks.values())}건). 아래는 확인된 {len(valid)}건만 센 탐지율입니다.", "",
                "| 판정 | 조건 | 탐지율(모든 심각도) | 탐지율(주요 이상) |", "| --- | --- | --- | --- |"]
        for (j, cond) in sorted({(r["judge"], r["condition"]) for r in first if r["variant"] == "degraded"}):
            deg = [r for r in first if r["judge"] == j and r["condition"] == cond and r["variant"] == "degraded" and r["page"] in valid]
            dm = [r for r in deg if r.get("detected_major", "") != ""]
            out.append(f"| {j} | {cond} | {wilson(sum(int(r['detected']) for r in deg), len(deg))} | "
                       f"{wilson(sum(int(r['detected_major']) for r in dm), len(dm))} |")
        out.append("")

    engines = [r for r in first if r["variant"].startswith("engine:")] if first else []
    if engines:
        out += ["## 실험 B: 엔진마다 이미지 판정 통과율", "",
                "합격은 주요(major)와 중대(critical) 오류가 하나도 없는 페이지입니다.", "",
                "| 판정 | 엔진 | 통과율 | 페이지당 오류 수 평균 |", "| --- | --- | --- | --- |"]
        by = defaultdict(list)
        for r in engines:
            by[(r["judge"], r["variant"].split(":", 1)[1])].append(r)
        for (j, e), rs in sorted(by.items()):
            out.append(f"| {j} | {e} | {wilson(sum(int(r['major_or_worse']) == 0 for r in rs), len(rs))} | "
                       f"{statistics.mean(int(r['n_errors']) for r in rs):.2f} |")
        out.append("")

    tr = rows("translations.csv") + rows("translations-names.csv")
    if tr:
        out += ["번역에 걸린 시간과 실패입니다. 실패한 호출은 다시 실행해 채운 것까지 세고, 번역하지 못한 페이지는 끝내 채우지 못한 페이지입니다.", "",
                "| 엔진 | 번역한 페이지 | 실패한 호출 | 번역하지 못한 페이지 | 페이지당 시간 중앙값(초) |", "| --- | --- | --- | --- | --- |"]
        by = defaultdict(list)
        for r in tr:
            by[r["engine"]].append(r)
        for e, rs in sorted(by.items()):
            ok = [float(r["seconds"]) for r in rs if not r["error"] and r["seconds"]]
            missing = len({r["page"] for r in rs if r["error"]} - {r["page"] for r in rs if not r["error"]})
            out.append(f"| {e} | {len(ok)} | {sum(1 for r in rs if r['error'])} | {missing} | {statistics.median(ok):.1f} |" if ok
                       else f"| {e} | 0 | {len(rs)} | {len({r['page'] for r in rs})} | - |")
        out.append("")

    sc = rows("translation-scores-summary.csv")
    if sc:
        out += ["공식 한국어 번역을 참조로 측정한 chrF와 COMET입니다(`score_translations.py`). 페이지 하나를 한 구간으로 보고, "
                "chrF는 말뭉치 점수, COMET은 Unbabel/wmt22-comet-da 페이지 점수의 평균입니다. 참조가 번역자 한 사람의 번역이라 "
                "다른 좋은 번역을 낮게 셉니다. 엔진마다 번역한 페이지가 달라 페이지 수를 함께 적습니다.", "",
                "| 엔진 | 페이지 | chrF | COMET 평균 |", "| --- | --- | --- | --- |"]
        for r in sorted(sc, key=lambda r: r["engine"]):
            out.append(f"| {r['engine']} | {r['pages']} | {r['chrf_corpus']} | {r['comet_mean'] or '-'} |")
        out.append("")

    rd = rows("bubble-reading.csv")
    if rd:
        out += ["## 실험 C: 말풍선 글 읽기", "", "CER은 SVG 글과 견준 문자 오류율이고, 읽는 차례가 틀려도 오류로 셉니다. 순서 무관 CER은 두 목록을 정렬해 견준 값입니다. SVG 요소 순서가 읽는 순서와 다른 페이지가 있어서 둘을 함께 적습니다.", "",
                "| 엔진 | 페이지 | CER 평균 | CER 중앙값 | 순서 무관 CER 평균 | 실패 | 페이지당 시간 중앙값(초) |", "| --- | --- | --- | --- | --- | --- | --- |"]
        by = defaultdict(list)
        for r in rd:
            by[r["engine"]].append(r)
        for e, rs in sorted(by.items()):
            ok = [r for r in rs if not r["error"]]
            cers = [float(r["cer"]) for r in ok]
            secs = [float(r["seconds"]) for r in ok if r["seconds"]]
            unord = [float(r["cer_unordered"]) for r in ok if r.get("cer_unordered")]
            out.append(f"| {e} | {len(ok)} | {statistics.mean(cers):.3f} | {statistics.median(cers):.3f} | "
                       f"{statistics.mean(unord):.3f} | {len(rs) - len(ok)} | {statistics.median(secs):.1f} |" if ok and unord
                       else f"| {e} | {len(ok)} | - | - | - | {len(rs) - len(ok)} | - |")
        out.append("")

    dg = rows("degradations.csv")
    if dg:
        ok = [r for r in dg if not r["error"]]
        kinds = defaultdict(int)
        for r in ok:
            kinds[r["kind"]] += 1
        out += ["## 만든 열화", "", f"만든 열화 {len(ok)}건, 실패 {len(dg) - len(ok)}건. 종류별: "
                + ", ".join(f"{k} {v}건" for k, v in sorted(kinds.items())) + ".", ""]

    (RES / "summary.md").write_text("\n".join(out))
    print(f"썼습니다: {(RES / 'summary.md').relative_to(HERE.parents[1])}")


if __name__ == "__main__":
    main()
