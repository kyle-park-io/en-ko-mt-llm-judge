"""요청자 채점 60건: 채점표를 만들고(sheet), 채운 채점표를 LLM 채점과 견준다(score).

계획서 5.4절의 사람 채점 60건이다. 60건이면 일치율 80%의 95% 신뢰구간이 ±10.1%p다.

    uv run python studies/translation-quality-evaluation/human_grading.py sheet
    uv run python studies/translation-quality-evaluation/human_grading.py html
    uv run python studies/translation-quality-evaluation/human_grading.py score --reviewed --sheet <내려받은 CSV>

뽑는 법: 운영 초안 133건에서 40건, opus-mt 번역 133건에서 20건을 씨앗값 20261206으로
엔진마다 무작위로 뽑고, 두 엔진을 섞어 차례를 다시 섞는다. 엔진 이름과 LLM 판정은 채점표에
넣지 않는다(눈가림). 엔진마다 몇 건을 뽑을지는 출처가 없는 판단이다. 운영 초안이 이 연구가
답하려는 실제 출력이라 더 많이 두고, opus-mt는 LLM이 불합격으로 본 출력에서도 일치를 재려고 둔다.

채점표와 정답 열쇠는 운영 원문이 들어 있어 git 밖 .work/human-grading/에 둔다(결정 0002).
결과(건수, 일치율, kappa)만 results/에 남긴다. 요청자가 사전 판정을 검토하기 전에는
results/agent-pregrade-agreement.csv에, 검토를 마치고 --reviewed로 실행하면 results/human-grading.csv에 쓴다.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / ".work"
OUT = WORK / "human-grading"
SHEET = OUT / "sheet.csv"
KEY = OUT / "key.csv"
SEED = 20261206
N_PRODUCTION, N_OPUS = 40, 20
MODEL = "claude-sonnet-5-5"
PASS, FAIL = "합격", "불합격"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def grades(name: str) -> dict[str, bool]:
    rows = csv.DictReader((HERE / "results" / f"{name}-grades.{MODEL}.csv").open())
    return {r["item_id"]: r["passed"] == "True" for r in rows if r["parsed"] == "True"}


def make_sheet() -> None:
    if SHEET.exists():
        raise SystemExit(f"{SHEET}가 이미 있습니다. 채운 채점표를 덮지 않으려고 멈춥니다. 새로 만들려면 그 파일을 옮긴 뒤 다시 실행합니다.")
    cases = {c["item_id"]: c for c in load_jsonl(WORK / "herald-lineage" / "cases.jsonl")}
    opus = {t["item_id"]: t["output"] for t in load_jsonl(WORK / "translations" / "opus-mt-tc-big-en-ko.jsonl")}
    prod_ok, opus_ok = grades("production-drafts"), grades("opus-mt-tc-big-en-ko")
    rng = random.Random(SEED)
    prod_ids = rng.sample(sorted(i for i in cases if i in prod_ok), N_PRODUCTION)
    opus_ids = rng.sample(sorted(i for i in opus if i in opus_ok and i in cases), N_OPUS)
    items = [("production-drafts", i, cases[i]["draft"]) for i in prod_ids] + \
            [("opus-mt-tc-big-en-ko", i, opus[i]) for i in opus_ids]
    rng.shuffle(items)
    OUT.mkdir(parents=True, exist_ok=True)
    with SHEET.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["번호", "원문(영어)", "번역(한국어)", "판정(합격 또는 불합격)", "짧은 평"])
        for n, (_, item_id, text) in enumerate(items, 1):
            w.writerow([n, cases[item_id]["source"], text, "", ""])
    with KEY.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "engine", "item_id"])
        for n, (engine, item_id, _) in enumerate(items, 1):
            w.writerow([n, engine, item_id])
    print(f"채점표 {SHEET}와 열쇠 {KEY}를 만들었습니다(운영 초안 {N_PRODUCTION}건, opus-mt {N_OPUS}건).")


def make_html() -> None:
    """채점표를 사전 판정 없이 브라우저에서 매기는 HTML 한 장(.work/human-grading/sheet.html)으로 만든다.

    2026-12-08 요청자가 사전 판정을 검토하는 방식 대신 눈가림으로 처음부터 매기는 방식을 골랐다. 사전 판정을
    보지 않으므로 그 판정에 쏠리지 않는다(Fort and Sagot 2010). 판정은 브라우저의 localStorage에 남고,
    'CSV 다운로드'가 score가 읽는 칸(번호, 판정(합격 또는 불합격), 짧은 평)으로 내려받는다.
    """
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    items = json.dumps([{"seq": int(r["번호"]), "source": r["원문(영어)"], "target": r["번역(한국어)"]} for r in rows],
                       ensure_ascii=False).replace("</", "<\\/")  # 글 안의 "</script>"가 스크립트를 닫지 않게
    page = (HERE / "human_grading_sheet.html").read_text().replace("/*ITEMS*/[]", items)
    (OUT / "sheet.html").write_text(page)
    print(f"{OUT / 'sheet.html'}에 {len(rows)}건을 썼습니다. 엔진 이름과 LLM 판정은 넣지 않았습니다.")


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    z, p = 1.96, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)


def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def specific_agreement(pairs: list[tuple[bool, bool]]) -> tuple[float | None, float | None]:
    """합격 쪽 일치(ppos)와 불합격 쪽 일치(pneg). 한쪽 판정이 거의 전부이면 kappa가 일치율과 따로 낮아지므로
    (Feinstein and Cicchetti 1990, J Clin Epidemiol 43(6) 543-549), 둘을 kappa와 함께 쓴다(Cicchetti and Feinstein 1990, 551-568).
    """
    a = sum(x and y for x, y in pairs)
    d = sum((not x) and (not y) for x, y in pairs)
    off = len(pairs) - a - d
    return (2 * a / (2 * a + off) if 2 * a + off else None, 2 * d / (2 * d + off) if 2 * d + off else None)


def score(sheet: Path, reviewed: bool) -> None:
    if not sheet.exists():
        raise SystemExit(f"{sheet}가 없습니다. 먼저 `human_grading.py sheet`로 만듭니다.")
    key = {int(r["number"]): r for r in csv.DictReader(KEY.open())}
    llm = {"production-drafts": grades("production-drafts"), "opus-mt-tc-big-en-ko": grades("opus-mt-tc-big-en-ko")}
    pairs: dict[str, list[tuple[bool, bool]]] = {"production-drafts": [], "opus-mt-tc-big-en-ko": []}
    blank, odd, changed = [], [], []
    items: list[dict] = []  # 건마다 사람과 LLM 판정. 글과 평은 넣지 않는다(결정 0002)
    for r in csv.DictReader(sheet.open(encoding="utf-8-sig")):
        n, verdict = int(r["번호"]), r["판정(합격 또는 불합격)"].strip()
        if r.get("에이전트 판정") and verdict and verdict != r["에이전트 판정"].strip():
            changed.append(n)
        if not verdict:
            blank.append(n)
            continue
        if verdict not in (PASS, FAIL):
            odd.append((n, verdict))
            continue
        k = key[n]
        pairs[k["engine"]].append((verdict == PASS, llm[k["engine"]][k["item_id"]]))
        items.append({"number": n, "engine": k["engine"], "item_id": k["item_id"],
                      "human_pass": verdict == PASS, "llm_pass": llm[k["engine"]][k["item_id"]]})
    if not any(pairs.values()):
        raise SystemExit(f"채점한 줄이 없습니다(빈 번호 {len(blank)}개, 다른 낱말 {len(odd)}개). '판정' 칸에 '합격'이나 '불합격'을 쓴 뒤 다시 실행합니다.")
    rows = []
    for engine, ps in list(pairs.items()) + [("all", pairs["production-drafts"] + pairs["opus-mt-tc-big-en-ko"])]:
        agree = sum(a == b for a, b in ps)
        lo, hi = wilson(agree, len(ps))
        kp = kappa(ps)
        rows.append({"engine": engine, "graded": len(ps), "agree": agree,
                     "agreement": f"{agree / len(ps):.3f}" if ps else "",
                     "ci95": f"{lo:.3f}-{hi:.3f}" if ps else "",
                     "kappa": f"{kp:.3f}" if kp is not None else "",
                     "p_pos": "" if (sp := specific_agreement(ps))[0] is None else f"{sp[0]:.3f}",
                     "p_neg": "" if sp[1] is None else f"{sp[1]:.3f}",
                     "sheet_pass": sum(a for a, _ in ps), "llm_pass": sum(b for _, b in ps)})
    # 요청자가 검토를 마쳤다고 밝히기 전(--reviewed 없이)의 값은 에이전트 사전 판정과 LLM 채점의 일치라,
    # 사람 평가 파일에 쓰지 않는다.
    name = "human-grading.csv" if reviewed else "agent-pregrade-agreement.csv"
    with (HERE / "results" / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if reviewed:  # 비교 페이지(build_comparison_page.py)가 글 묶음마다 일치율을 다시 센다
        with (HERE / "results" / "human-grading-items.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(items[0]))
            w.writeheader()
            w.writerows(sorted(items, key=lambda i: i["number"]))
    for r in rows:
        print(r)
    if any("에이전트 판정" in r for r in [next(csv.DictReader(sheet.open(encoding="utf-8-sig")), {})]):
        print(f"사전 판정에서 바꾼 줄 {len(changed)}개: {changed}. 바꾼 줄이 적으면 사전 판정에 쏠렸을 수 있습니다(Berzak et al. 2016).")
    if blank:
        print(f"판정이 빈 번호 {len(blank)}개: {blank}. 채우면 다시 실행합니다.")
    if odd:
        print(f"'합격'이나 '불합격'이 아닌 판정: {odd}. 두 낱말 가운데 하나로 고친 뒤 다시 실행합니다.")


def prefill() -> None:
    """에이전트의 사전 판정(.work/human-grading/agent-pregrade.csv)을 채점표에 채운다.

    요청자는 동의하지 않는 줄의 '판정'만 고친다. 사전 판정은 검증받을 채점 모델과 다른 모델이 LLM 판정을
    보지 않고 매긴 값이고, '에이전트 판정' 열을 남겨 score가 바꾼 줄 수를 센다. 판정이 하나라도 채워진
    채점표는 덮지 않는다.
    """
    pre = {r["번호"]: r for r in csv.DictReader((OUT / "agent-pregrade.csv").open(encoding="utf-8-sig"))}
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    if any(r.get("에이전트 판정") for r in rows):
        raise SystemExit("이미 사전 판정을 채운 채점표입니다.")
    if any(r["판정(합격 또는 불합격)"].strip() for r in rows):
        raise SystemExit("요청자가 판정을 쓴 채점표라 덮지 않습니다.")
    out = []
    for r in rows:
        a = pre[r["번호"]]
        out.append({"번호": r["번호"], "원문(영어)": r["원문(영어)"], "번역(한국어)": r["번역(한국어)"],
                    "에이전트 판정": a["에이전트 판정"], "에이전트 평": a["에이전트 평"],
                    "판정(합격 또는 불합격)": a["에이전트 판정"], "짧은 평": ""})
    with SHEET.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{SHEET}에 사전 판정 {len(out)}건을 채웠습니다(불합격 {sum(o['에이전트 판정'] == FAIL for o in out)}건).")


def edits() -> None:
    """운영 검수자가 남긴 신호(고쳐 냈는지, 고친 이유의 판정)와 LLM 판정을 견준다.

    사람이 새로 채점하지 않아도 읽을 수 있는 사람 신호다. 고친 이유(언어 기준으로 꼭 고쳐야 했는지)는
    results/herald-edits.csv에서 미리 적은 규칙으로 판정한 값이라 사람의 직접 판정은 아니다.
    """
    import re
    g = {r["item_id"]: r for r in csv.DictReader((HERE / "results" / f"production-drafts-grades.{MODEL}.csv").open())
         if r["parsed"] == "True"}
    need = {}
    for r in csv.DictReader((HERE / "results" / "herald-edits.csv").open()):
        m = re.search(r"status/(\d+)", r["원문 링크"])
        if m:
            need["x:" + m.group(1)] = r["언어 기준 필요성"]
    groups = {"그대로 낸 글": [], "고쳐 낸 글": [], "고친 이유가 취향": [], "고친 이유가 언어 오류": []}
    for k, r in g.items():
        passed = r["passed"] == "True"
        if r["human"] == "accepted":
            groups["그대로 낸 글"].append(passed)
        else:
            groups["고쳐 낸 글"].append(passed)
            if need.get(k) == "필요":
                groups["고친 이유가 언어 오류"].append(passed)
            elif need.get(k) == "취향":
                groups["고친 이유가 취향"].append(passed)
    rows = []
    for name, ps in groups.items():
        n, k = len(ps), sum(ps)
        lo, hi = wilson(k, n) if n else (0.0, 0.0)
        rows.append({"group": name, "items": n, "llm_pass": k, "llm_fail": n - k,
                     "llm_pass_rate": f"{k / n:.3f}" if n else "", "ci95": f"{lo:.3f}-{hi:.3f}" if n else ""})
    out = HERE / "results" / "human-edit-signal.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print(f"{out}에 썼습니다.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["sheet", "html", "prefill", "score", "edits"])
    p.add_argument("--reviewed", action="store_true", help="요청자가 사전 판정을 모두 검토했거나 html 채점지에서 직접 매겼을 때만 붙인다. 붙이면 results/human-grading.csv에 쓴다")
    p.add_argument("--sheet", type=Path, default=SHEET, help="score에서 읽을 채운 채점표(기본: .work/human-grading/sheet.csv)")
    a = p.parse_args()
    {"sheet": make_sheet, "html": make_html, "prefill": prefill, "edits": edits}.get(a.step, lambda: score(a.sheet, a.reviewed))()
