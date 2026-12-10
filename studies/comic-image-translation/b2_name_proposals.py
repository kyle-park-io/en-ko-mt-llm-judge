"""Question B2, split as in docs/program/PLAN.md 9.3 item 3 (after WMT21's terminology task, which
measures whether a system uses given terms apart from how good the terms are).

1. Proposal stability: new_names.py ran four times (results/new-names.json, new-names-r2.json,
   -r3.json, -r4.json). For each first-appearing reference name (cases/names.json, not in the
   prior-episode table, present in a selected page's English), whether each run proposed a
   rendering, whether the four renderings are the same, and whether each equals the official one.
2. Classes of the names whose run-1 rendering differs from the official one: the agent's labels and
   a second annotator's labels under the rules fixed in PLAN 9.3 before classifying
   (results/b2-mismatch-labels-agent.csv, -second.csv), with Cohen's kappa.

No model calls. Usage: uv run python studies/comic-image-translation/b2_name_proposals.py
"""
from __future__ import annotations

import csv
import json
from collections import Counter

from page_cases import HERE, RESULTS, TRANSLATIONS, prior_table_for, selected_pages

RUNS = ["new-names.json", "new-names-r2.json", "new-names-r3.json", "new-names-r4.json"]
LABELS = RESULTS  # copied from .work/comic-runs/ after both annotators finished


def kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def main() -> None:
    gold = json.loads((HERE / "cases" / "names.json").read_text())
    runs = [json.loads((RESULTS / r).read_text()) for r in RUNS]
    names = {}  # (episode, en casefold) -> official ko, en
    for p in selected_pages():
        known = {en.casefold() for en, _ in prior_table_for(p)}
        text = " ".join(p.en).casefold()
        for d in gold.get(p.episode, []):
            if d["en"].casefold() not in known and d["en"].casefold() in text:
                names[(p.episode, d["en"].casefold())] = (d["ko"], d["en"])
    proposed_all, same_all, official = 0, 0, [0] * len(RUNS)
    for (episode, key), (ko, _en) in sorted(names.items()):
        picks = [{d["en"].casefold(): d["ko"] for d in run.get(episode, [])}.get(key) for run in runs]
        for i, pk in enumerate(picks):
            official[i] += pk == ko
        if all(picks):
            proposed_all += 1
            same_all += len(set(picks)) == 1
    n = len(names)
    print(f"처음 나온 이름(에피소드마다 하나로 센 것) {n}개")
    print(f"네 번 모두 표기를 낸 이름 {proposed_all}개, 그 가운데 네 번 표기가 같은 이름 {same_all}개 "
          f"({same_all / proposed_all:.1%})")
    for r, k in zip(RUNS, official):
        print(f"  {r}: 공식 표기와 같은 제안 {k}/{n} ({k / n:.1%})")
    # Consistency inside an episode: for each run-1 rendering, every selected page whose English has the
    # name, and whether claude-text-prior-new's Korean on that page contains the rendering.
    pick1 = {(ep, d["en"].casefold()): d["ko"] for ep, ds in runs[0].items() for d in ds}
    pages_per, kept_all = {}, {}
    for p in selected_pages():
        f = TRANSLATIONS / "claude-text-prior-new" / f"{p.page}.json"
        if not f.exists():
            continue
        ko_text = " ".join(json.loads(f.read_text())["korean"])
        text = " ".join(p.en).casefold()
        for (ep, key), ko in pick1.items():
            if ep == p.episode and key in text:
                pages_per[(ep, key)] = pages_per.get((ep, key), 0) + 1
                kept_all[(ep, key)] = kept_all.get((ep, key), True) and ko in ko_text
    multi = [k for k, n in pages_per.items() if n > 1]
    print(f"정한 표기가 있는 이름 {len(pages_per)}개(선택 페이지에 나온 것), 모든 페이지에서 그 표기를 쓴 이름 "
          f"{sum(kept_all.values())}개; 두 쪽 이상 나온 이름 {len(multi)}개 가운데 모든 쪽에서 같은 표기 "
          f"{sum(kept_all[k] for k in multi)}개")
    a = {r["en"]: r["label"] for r in csv.DictReader((LABELS / "b2-mismatch-labels-agent.csv").open())}
    b = {r["en"]: r["label"] for r in csv.DictReader((LABELS / "b2-mismatch-labels-second.csv").open())}
    keys = sorted(a)
    print(f"공식 표기와 다른 이름 {len(keys)}개의 갈래(에이전트 / 두 번째 판정): "
          f"{dict(Counter(a.values()))} / {dict(Counter(b[k] for k in keys))}")
    print(f"일치 {sum(a[k] == b[k] for k in keys)}/{len(keys)}, Cohen's kappa {kappa([a[k] for k in keys], [b[k] for k in keys]):.3f}")
    for k in keys:
        if a[k] != b[k]:
            print(f"  갈린 이름: {k} 에이전트 {a[k]}, 두 번째 판정 {b[k]}")


if __name__ == "__main__":
    main()
