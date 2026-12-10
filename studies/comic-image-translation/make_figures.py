"""results/summary.md의 표를 읽어 results/figures/에 차트 SVG 세 개를 만든다.

summary.md는 summarize.py가 CSV로 만든 정본이라, 이 스크립트는 숫자를 다시 계산하지 않고
그 표의 값을 그대로 그린다. 순서는 summarize.py 다음이다.

    uv run python studies/comic-image-translation/summarize.py
    uv run python studies/comic-image-translation/make_figures.py

탐지율 그림(detection-by-condition.svg)은 점과 95% Wilson 구간을 그린 강조형 점 그림이다.
말하려는 것이 「이미지 조건에서 올랐다」 하나라 이미지 조건만 Primer 강조 파랑(#0969da, 어두운 테마
#4493f8)으로 칠하고 나머지는 회색으로 둔다(dataviz 스킬 choosing-a-form.md의 emphasis). 그림 제목은
문서의 그림 설명이 맡아 그림 안에 넣지 않는다(Wilke, Fundamentals of Data Visualization 22장).
나머지 두 막대 차트의 색은 Claude Code dataviz 스킬의 기준 팔레트(범주 1~3번)이고, validate_palette.js로
라이트 모드와 다크 모드 모두 검사했다(2026-12-06). 라이트 모드에서 2, 3번은 대비가 3:1 아래라
막대마다 값을 글자로 쓴다.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUMMARY = HERE / "results" / "summary.md"
OUT = HERE / "results" / "figures"

LIGHT = ["#257de0", "#f47230", "#00b894"]
DARK = ["#338ced", "#e76624", "#00a888"]
FONT = "'Pretendard', system-ui, -apple-system, 'Noto Sans KR', 'Apple SD Gothic Neo', sans-serif"
ACCENT = ("#0969da", "#4493f8")   # Primer accent.fg, light and dark
MUTED = ("#6e7781", "#9198a1")    # Primer fg.muted, light and dark


def rate(cell: str) -> tuple[float, int, int, float, float]:
    """「29.2% (35/120, 95% 구간 21.8\\~37.8%)」를 (비율, k, n, 구간 아래, 구간 위)로."""
    m = re.match(r"([\d.]+)% \((\d+)/(\d+), 95% 구간 ([\d.]+)\\?~([\d.]+)%\)", cell)
    if not m:
        raise SystemExit(f"비율과 구간이 아닌 칸: {cell}")
    return float(m[1]), int(m[2]), int(m[3]), float(m[4]), float(m[5])


def dot_ci_chart(path: Path, title: str, desc: str, groups: list[tuple[str, list[tuple[str, tuple, bool]]]],
                 vmax: float, ticks: list[float], axis_label: str) -> None:
    """묶음마다 행 여러 개, 행마다 점(비율)과 가로 선(95% 구간). 강조 행만 파랑, 나머지는 회색."""
    # 620 px wide: close to the A4 report text column (612 px), so 12 px labels print near 9 pt.
    W, left, right, top = 620, 200, 70, 14
    row_h, head_h, group_gap = 24, 22, 10
    plot_w = W - left - right
    rows_h = sum(head_h + len(rows) * row_h + group_gap for _, rows in groups) - group_gap
    H = top + rows_h + 50
    sx = lambda v: left + plot_w * v / vmax
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-labelledby="t d">', f'<title id="t">{escape(title)}</title>',
           f'<desc id="d">{escape(desc)}</desc>',
           "<style>"
           f"text{{font-family:{FONT};fill:#1f2328}}.sub{{fill:#59636e}}.bg{{fill:#ffffff}}"
           ".grid{stroke:#d8dee4;stroke-width:1}.axis{stroke:#818b98;stroke-width:1}"
           f".hi{{fill:{ACCENT[0]};stroke:{ACCENT[0]}}}.lo{{fill:{MUTED[0]};stroke:{MUTED[0]}}}"
           "@media (prefers-color-scheme: dark){.bg{fill:#0d1117}text{fill:#f0f6fc}.sub{fill:#9198a1}"
           ".grid{stroke:#3d444d}.axis{stroke:#656c76}"
           f".hi{{fill:{ACCENT[1]};stroke:{ACCENT[1]}}}.lo{{fill:{MUTED[1]};stroke:{MUTED[1]}}}}}"
           "</style>", f'<rect class="bg" width="{W}" height="{H}"/>']
    for t in ticks:
        x = sx(t)
        # Values are written beside each dot, so no gridlines: they crossed the value labels (EU data
        # visualisation guide, "the grid lines can be left out"). Short ticks under the axis stay.
        out.append(f'<line class="axis" x1="{x:.1f}" y1="{top + rows_h}" x2="{x:.1f}" y2="{top + rows_h + 4}"/>')
        out.append(f'<text class="sub" x="{x:.1f}" y="{top + rows_h + 18}" font-size="12" '
                   f'text-anchor="middle">{t:.0f}%</text>')
    out.append(f'<text class="sub" x="{left + plot_w / 2:.1f}" y="{top + rows_h + 40}" font-size="12" '
               f'text-anchor="middle">{escape(axis_label)}</text>')
    y = top
    for gname, rows in groups:
        out.append(f'<text x="20" y="{y + 15}" font-size="13" font-weight="600">{escape(gname)}</text>')
        y += head_h
        for label, (v, k, n, lo, hi), strong in rows:
            cls, cy = ("hi" if strong else "lo"), y + row_h / 2
            weight = ' font-weight="600"' if strong else ""
            out.append(f'<text x="{left - 14}" y="{cy + 4.5:.1f}" font-size="13" text-anchor="end"{weight}>'
                       f'{escape(label)}</text>')
            out.append(f'<g class="{cls}"><title>{escape(f"{gname}, {label}: {v:.1f}% ({k}/{n}), 95% 구간 {lo:.1f}~{hi:.1f}%")}</title>'
                       f'<line x1="{sx(lo):.1f}" y1="{cy:.1f}" x2="{sx(hi):.1f}" y2="{cy:.1f}" stroke-width="2"/>'
                       f'<circle cx="{sx(v):.1f}" cy="{cy:.1f}" r="5" stroke="none"/></g>')
            out.append(f'<text x="{sx(hi) + 8:.1f}" y="{cy + 4.5:.1f}" font-size="12"{weight}>{v:.1f}%</text>')
            y += row_h
        y += group_gap
    out.append(f'<line class="axis" x1="{left}" y1="{top + rows_h}" x2="{left + plot_w}" y2="{top + rows_h}"/>')
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n")


def tables(text: str) -> list[list[list[str]]]:
    """마크다운 표마다 줄 목록(칸 목록)을 돌려준다. 머리줄을 첫 줄로 둔다."""
    found, cur = [], []
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(set(c) <= {"-", " "} for c in cells):
                cur.append(cells)
        elif cur:
            found.append(cur)
            cur = []
    if cur:
        found.append(cur)
    return found


def table_with(text: str, header: list[str]) -> list[list[str]]:
    for t in tables(text):
        if t[0] == header:
            return t[1:]
    raise SystemExit(f"summary.md에서 머리줄 {header}인 표를 찾지 못했습니다. summarize.py를 먼저 실행합니다.")


def pct(cell: str) -> float:
    m = re.match(r"([\d.]+)%", cell)
    if not m:
        raise SystemExit(f"비율이 아닌 칸: {cell}")
    return float(m.group(1))


def style() -> str:
    light = "".join(f".s{i}{{fill:{c}}}" for i, c in enumerate(LIGHT))
    dark = "".join(f".s{i}{{fill:{c}}}" for i, c in enumerate(DARK))
    return (
        "<style>"
        f"text{{font-family:{FONT};fill:#191919}}.sub{{fill:#666666}}.bg{{fill:#ffffff}}"
        f".grid{{stroke:#e6e6e6;stroke-width:1}}.axis{{stroke:#bdbdbd;stroke-width:1}}{light}"
        "@media (prefers-color-scheme: dark){"
        ".bg{fill:#191919}text{fill:#efefef}.sub{fill:#9c9c9c}"
        f".grid{{stroke:#383838}}.axis{{stroke:#5a5a5a}}{dark}}}"
        "</style>"
    )


def bar(x: float, y: float, w: float, h: float, cls: str, tip: str) -> str:
    """기준선에 붙은 왼쪽은 각지고, 값 쪽 끝만 4px 둥근 막대."""
    r = min(4.0, w / 2, h / 2)
    if w <= 0:
        return ""
    d = (f"M{x:.1f},{y:.1f}h{w - r:.1f}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r:.1f}"
         f"a{r},{r} 0 0 1 -{r},{r}h-{w - r:.1f}z")
    return f'<path class="{cls}" d="{d}"><title>{escape(tip)}</title></path>'


def hbar_chart(path: Path, title: str, subtitle: str, groups: list[tuple[str, list[tuple[float, str]]]],
               series: list[str], vmax: float, ticks: list[float], fmt, axis_label: str) -> None:
    """가로 막대 차트. groups는 (묶음 이름, [(값, 값 글자)]), series는 계열 이름(하나면 범례 없음)."""
    W, left, right = 760, 220, 70
    bar_h, gap, group_gap = 18, 2, 18
    top = 78 if len(series) > 1 else 70
    plot_w = W - left - right
    rows_h = sum(len(vals) * (bar_h + gap) - gap + group_gap for _, vals in groups) - group_gap
    H = top + rows_h + 56
    sx = lambda v: left + plot_w * v / vmax
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'role="img" aria-labelledby="t d">', f'<title id="t">{escape(title)}</title>',
           f'<desc id="d">{escape(subtitle)}</desc>', style(),
           f'<rect class="bg" width="{W}" height="{H}"/>',
           f'<text x="20" y="28" font-size="17" font-weight="600">{escape(title)}</text>',
           f'<text class="sub" x="20" y="48" font-size="13">{escape(subtitle)}</text>']
    if len(series) > 1:
        lx = 20
        for i, name in enumerate(series):
            out.append(f'<rect class="s{i}" x="{lx}" y="58" width="12" height="12" rx="2"/>')
            out.append(f'<text x="{lx + 18}" y="69" font-size="13">{escape(name)}</text>')
            lx += 18 + 14 * len(name) + 24
    for t in ticks:
        x = sx(t)
        out.append(f'<line class="grid" x1="{x:.1f}" y1="{top - 4}" x2="{x:.1f}" y2="{top + rows_h + 4}"/>')
        out.append(f'<text class="sub" x="{x:.1f}" y="{top + rows_h + 22}" font-size="12" '
                   f'text-anchor="middle">{escape(fmt(t))}</text>')
    out.append(f'<text class="sub" x="{left + plot_w / 2:.1f}" y="{top + rows_h + 44}" font-size="12" '
               f'text-anchor="middle">{escape(axis_label)}</text>')
    y = top
    for name, vals in groups:
        block = len(vals) * (bar_h + gap) - gap
        out.append(f'<text x="{left - 12}" y="{y + block / 2 + 5:.1f}" font-size="13" '
                   f'text-anchor="end">{escape(name)}</text>')
        for i, (v, label) in enumerate(vals):
            s = series[i] if len(series) > 1 else ""
            tip = f"{name}{', ' + s if s else ''}: {label}"
            out.append(bar(left, y, sx(v) - left, bar_h, f"s{i if len(series) > 1 else 0}", tip))
            out.append(f'<text x="{sx(v) + 6:.1f}" y="{y + bar_h - 4}" font-size="12">{escape(label)}</text>')
            y += bar_h + gap
        y += group_gap - gap
    out.append(f'<line class="axis" x1="{left}" y1="{top - 4}" x2="{left}" y2="{top + rows_h + 4}"/>')
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n")


def main() -> None:
    text = SUMMARY.read_text()
    OUT.mkdir(parents=True, exist_ok=True)

    judges = [("claude-r2", "Claude 2회차(이름 대응표)"), ("claude", "Claude 1회차"),
              ("qwen", "Qwen3-VL-4B 4비트")]
    conds = [("text", "텍스트만"), ("image", "페이지 이미지"), ("blank", "빈 이미지")]
    adj = table_with(text, ["판정", "탐지 기준", "조건", "우연 기준선", "보정 탐지율"])
    val = {(r[0], r[2]): rate(r[4]) for r in adj if r[1] == "주요 이상"}
    groups = [(label, [(cl, val[(j, c)], c == "image") for c, cl in conds]) for j, label in judges]
    dot_ci_chart(OUT / "detection-by-condition.svg", "판정 모델과 조건마다 보정 탐지율(주요 이상)",
                 "그림과 어긋나게 고친 번역을 찾은 비율. 점은 비율, 가로 선은 95% Wilson 구간입니다",
                 groups, 80, [0, 20, 40, 60, 80], "보정 탐지율(가로 선은 95% 구간)")

    names = {"claude-image-names": "Claude 이미지와 이름 대응표", "claude-text-names": "Claude 텍스트와 이름 대응표",
             "claude-image": "Claude 이미지", "claude-text": "Claude 텍스트", "qwen-text": "Qwen3-VL-4B 텍스트",
             "qwen-image": "Qwen3-VL-4B 이미지", "opus-mt": "opus-mt-tc-big-en-ko"}
    passes = table_with(text, ["판정", "엔진", "통과율", "페이지당 오류 수 평균"])
    rows = sorted(((pct(r[2]), names[r[1]]) for r in passes if r[0] == "claude-r2"), reverse=True)
    hbar_chart(OUT / "pass-rate-by-engine.svg", "엔진마다 통과율",
               "Claude 2회차 판정 모델이 이미지를 보고 주요와 중대 오류가 없다고 본 페이지 비율",
               [(n, [(v, f"{v:.1f}%")]) for v, n in rows], ["통과율"], 100, [0, 25, 50, 75, 100],
               lambda t: f"{t:.0f}%", "통과율")

    ocr_names = {"claude": "Claude", "qwen": "Qwen3-VL-4B 4비트", "ppocr": "PP-OCRv5", "florence2": "Florence-2-large"}
    cer = table_with(text, ["엔진", "페이지", "CER 평균", "CER 중앙값", "순서 무관 CER 평균", "실패", "페이지당 시간 중앙값(초)"])
    rows = sorted((float(r[3]), ocr_names[r[0]]) for r in cer)
    hbar_chart(OUT / "cer-by-engine.svg", "엔진마다 말풍선 글 CER 중앙값",
               "SVG 글과 견준 문자 오류율, 낮을수록 정확합니다", [(n, [(v, f"{v:.3f}")]) for v, n in rows],
               ["CER 중앙값"], 0.5, [0, 0.1, 0.2, 0.3, 0.4, 0.5], lambda t: f"{t:.1f}", "CER 중앙값")
    print(f"{OUT}에 SVG 3개를 만들었습니다.")


if __name__ == "__main__":
    main()
