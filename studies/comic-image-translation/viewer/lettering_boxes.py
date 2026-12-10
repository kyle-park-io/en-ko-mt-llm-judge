"""Where each English lettering element sits on a Pepper&Carrot page image, for the result viewer's pins and boxes.

Three measures, in page percent of the JPG (x0, y0, x1, y1), best first:
  query_boxes(svg)           the box Inkscape draws for each text element (`inkscape --query-all`); Inkscape made
                             these files and renders their SVG 1.2 flowRoot text, which browsers do not
  flow_boxes(svg)            the SVG text region, shrunk to the line count; works for every page
  ink_boxes(svg, en, kr)     the pixels where the English lettering is actually inked: the English and Korean images
                             share the art and differ only in lettering, so an English ink pixel differs from the
                             Korean image and is closer to the bubble's text colour in English than in Korean
pins_and_boxes() takes, per bubble, the Inkscape box, else the ink box, else the flow box moved by the page offset.
All are keyed by element id. The ink and flow measures were tuned on E01P01, E02P03 and E04P01 on 2026-12-10;
over all 120 pages the ink box covered part of the lettering or sat beside it on dense pages (E24P03), and the flow
box sat -8% to +3% of the page width off the lettering, so they remain only for a machine without Inkscape.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

TEXT_TAGS = ("flowRoot", "text")
LINE_TAGS = ("flowPara", "tspan")


def _loc(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _mul(A, B):
    a, b, c, d, e, f = A
    g, h, i, j, k, l = B
    return [a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f]


def _mat(s: str | None):
    M = [1, 0, 0, 1, 0, 0]
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        a = [float(x) for x in re.split(r"[ ,]+", args.strip()) if x]
        if name == "matrix":
            N = a
        elif name == "translate":
            N = [1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0]
        elif name == "scale":
            N = [a[0], 0, 0, a[1] if len(a) > 1 else a[0], 0, 0]
        elif name == "rotate":
            r = math.radians(a[0])
            N = [math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0]
            if len(a) == 3:
                N = _mul(_mul([1, 0, 0, 1, a[1], a[2]], N), [1, 0, 0, 1, -a[1], -a[2]])
        else:
            continue
        M = _mul(M, N)
    return M


def _app(M, x, y):
    return M[0] * x + M[2] * y + M[4], M[1] * x + M[3] * y + M[5]


def _elements(svg: Path):
    """(id, lines, style, matrix, element) for every text element with text, in document order."""
    out = []

    def walk(el, M):
        M = _mul(M, _mat(el.get("transform")))
        if _loc(el.tag) in TEXT_TAGS:
            lines = [c.text.strip() for c in el.iter() if _loc(c.tag) in LINE_TAGS and c.text and c.text.strip()]
            if lines:
                style = " ".join((c.get("style") or "") for c in el.iter())
                out.append((el.get("id") or f"#{len(out)}", lines, style, M, el))
            return
        for c in el:
            walk(c, M)

    root = ET.parse(svg).getroot()
    walk(root, [1, 0, 0, 1, 0, 0])
    return root, out


def _page_px(root, jpg_w: int, jpg_h: int):
    """SVG units to JPG pixels: the JPG is the SVG page scaled to its width, cropped at the top."""
    s = jpg_w / float(root.get("width"))
    crop = float(root.get("height")) * s - jpg_h
    return s, crop


def flow_boxes(svg: Path, jpg_w: int, jpg_h: int) -> dict[str, list[float]]:
    """Text region of each element, shrunk to its wrapped line count (glyph width 0.62 of the font size, a judgment
    that matched the three measured pages)."""
    root, els = _elements(svg)
    s, crop = _page_px(root, jpg_w, jpg_h)
    out = {}
    for eid, lines, st, M, el in els:
        fs = [float(x) for x in re.findall(r"font-size:([\d.]+)px", st)]
        f = max(fs) if fs else 40.0
        lhs = [(float(v) / 100 if u == "%" else float(v)) for v, u in re.findall(r"line-height:([\d.]+)(%?)", st)]
        lhs = [v for v in lhs if v > 0.5]
        lh = lhs[0] if lhs else 1.25
        pts = None
        for r in el.iter():
            if _loc(r.tag) == "rect":
                RM = _mul(M, _mat(r.get("transform")))
                x, y, w, h = (float(r.get(k, 0)) for k in ("x", "y", "width", "height"))
                center = "text-align:center" in st or "text-anchor:middle" in st
                tw = min(w, max(len(l) for l in lines) * f * 0.55)
                nl = sum(max(1, math.ceil(len(l) * f * 0.62 / w)) for l in lines) if w else len(lines)
                x0 = (x + w / 2 - tw / 2) if center else x
                fh = min(h, nl * f * lh) if h else nl * f * lh
                pts = [_app(RM, x0, y), _app(RM, x0 + tw, y), _app(RM, x0, y + fh), _app(RM, x0 + tw, y + fh)]
                break
        if pts is None:
            pts = [_app(M, float(t.get("x").split()[0]), float(t.get("y").split()[0]))
                   for t in el.iter() if t.get("x") and t.get("y")]
            if pts:
                x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
                pts += [(x0 + max(len(l) for l in lines) * f * 0.55, y0 + len(lines) * f * lh)]
        if not pts:
            continue
        xs = [p[0] * s for p in pts]
        ys = [p[1] * s - crop for p in pts]
        clip = lambda v: max(0.0, min(100.0, v))
        out[eid] = [round(clip(min(xs) / jpg_w * 100), 2), round(clip(min(ys) / jpg_h * 100), 2),
                    round(clip(max(xs) / jpg_w * 100), 2), round(clip(max(ys) / jpg_h * 100), 2)]
    return out


def query_boxes(svg: Path, jpg_w: int, jpg_h: int, exe: str = "inkscape") -> dict[str, list[float]]:
    """Inkscape's box of each text element; {} when Inkscape is not installed."""
    import shutil
    import subprocess
    if not shutil.which(exe):
        return {}
    root, els = _elements(svg)
    s, crop = _page_px(root, jpg_w, jpg_h)
    out = subprocess.run([exe, "--query-all", str(svg)], capture_output=True, text=True, timeout=120, check=True).stdout
    found = {}
    for line in out.splitlines():
        parts = line.strip().split(",")
        if len(parts) == 5:
            try:
                found[parts[0]] = [float(v) for v in parts[1:]]
            except ValueError:
                continue
    clip = lambda v: round(max(0.0, min(100.0, v)), 2)
    boxes = {}
    for eid, *_ in els:
        if eid in found:
            x, y, w, h = found[eid]
            boxes[eid] = [clip(x * s / jpg_w * 100), clip((y * s - crop) / jpg_h * 100),
                          clip((x + w) * s / jpg_w * 100), clip(((y + h) * s - crop) / jpg_h * 100)]
    return boxes


def _fills(els):
    import numpy as np
    out = []
    for _, _, st, _, _ in els:
        m = re.search(r"fill:#([0-9a-fA-F]{6})", st)
        out.append(np.array([int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)]) if m else np.zeros(3))
    return out


def ink_boxes(svg: Path, en_jpg: Path, kr_jpg: Path) -> dict[str, list[float] | None]:
    """Inked English lettering per element; None for an element whose ink was not found."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    en = np.asarray(Image.open(en_jpg).convert("RGB"), dtype=np.float32)
    kr = np.asarray(Image.open(kr_jpg).convert("RGB"), dtype=np.float32)
    if en.shape != kr.shape:
        return {}
    H, Wd = en.shape[:2]
    root, els = _elements(svg)
    s, crop = _page_px(root, Wd, H)
    flow = {}
    for eid, lines, st, M, el in els:  # the element's region, its height cut to the unwrapped line count
        fs = [float(x) for x in re.findall(r"font-size:([\d.]+)px", st)]
        lhs = [(float(v) / 100 if u == "%" else float(v)) for v, u in re.findall(r"line-height:([\d.]+)(%?)", st)]
        lhs = [v for v in lhs if v > 0.5]
        lh = lhs[0] if lhs else 1.25
        pts = []
        for r in el.iter():
            if _loc(r.tag) == "rect":
                RM = _mul(M, _mat(r.get("transform")))
                x, y, w, h = (float(r.get(k, 0)) for k in ("x", "y", "width", "height"))
                if fs and len(lines) * max(fs) * lh > 1:
                    h = min(h, len(lines) * max(fs) * lh)
                pts += [_app(RM, x, y), _app(RM, x + w, y), _app(RM, x, y + h), _app(RM, x + w, y + h)]
        if not pts:
            pts = [_app(M, float(t.get("x").split()[0]), float(t.get("y").split()[0]))
                   for t in el.iter() if t.get("x") and t.get("y")]
        xs = [p[0] * s for p in pts]
        ys = [p[1] * s - crop for p in pts]
        flow[eid] = (min(xs), min(ys), max(xs), max(ys)) if pts else (0, 0, 0, 0)
    ids = [e[0] for e in els]
    regions = [flow[i] for i in ids]
    col = _fills(els)
    diff = np.abs(en - kr).sum(2) > 90  # JPEG noise between the two editions stays under this
    owner = np.full((H, Wd), -1)
    for k, (x0, y0, x1, y1) in enumerate(regions):
        X0, Y0, X1, Y1 = int(max(0, x0 - 40)), int(max(0, y0 - 40)), int(min(Wd, x1 + 40)), int(min(H, y1 + 70))
        if X1 <= X0 or Y1 <= Y0:
            continue
        c = col[k]
        de = np.abs(en[Y0:Y1, X0:X1] - c).sum(2)
        dk = np.abs(kr[Y0:Y1, X0:X1] - c).sum(2)
        m = diff[Y0:Y1, X0:X1] & (de < dk) & (de < 220)
        owner[Y0:Y1, X0:X1][m & (owner[Y0:Y1, X0:X1] < 0)] = k
    ink = owner >= 0
    lab, _ = ndimage.label(ndimage.binary_dilation(ink, iterations=2))
    cen = [((x0 + x1) / 2, (y0 + y1) / 2) for x0, y0, x1, y1 in regions]
    blobs: dict[int, list] = {}
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is None:
            continue
        ys, xs = np.nonzero((lab[sl] == i) & ink[sl])
        if len(xs) < 6:  # JPEG noise
            continue
        cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
        inside = [k for k, (x0, y0, x1, y1) in enumerate(regions) if x0 - 40 <= cx <= x1 + 40 and y0 - 40 <= cy <= y1 + 70]
        if not inside:
            continue
        k = min(inside, key=lambda k: (cen[k][0] - cx) ** 2 + (cen[k][1] - cy) ** 2)
        blobs.setdefault(k, []).append((ys + sl[0].start, xs + sl[1].start))
    # An element left without ink shares a blob with a neighbour when the letters touch (two 'SHH' side by side):
    # the later-starting element owns the neighbour's pixels from its own start edge on.
    for k in [k for k in range(len(regions)) if k not in blobs]:
        x0, y0, x1, y1 = regions[k]
        best = None
        for j, bl in blobs.items():
            ys = np.concatenate([b[0] for b in bl])
            xs = np.concatenate([b[1] for b in bl])
            hit = ((xs >= x0 - 40) & (xs <= x1 + 40) & (ys >= y0 - 40) & (ys <= y1 + 40)).sum()
            if hit and (best is None or hit > best[0]):
                best = (hit, j, ys, xs)
        if not best:
            continue
        _, j, ys, xs = best
        sk, sj = regions[k][:2], regions[j][:2]
        dx, dy = sk[0] - sj[0], sk[1] - sj[1]
        if abs(dx) >= abs(dy):
            mine = (xs >= sk[0]) if dx > 0 else (xs < sj[0])
        else:
            mine = (ys >= sk[1]) if dy > 0 else (ys < sj[1])
        blobs[k] = [(ys[mine], xs[mine])]
        blobs[j] = [(ys[~mine], xs[~mine])]
    out: dict[str, list[float] | None] = {i: None for i in ids}
    for k, bl in blobs.items():
        ys = np.concatenate([b[0] for b in bl])
        xs = np.concatenate([b[1] for b in bl])
        if len(ys):  # drop sparse row bands: a bubble outline that differs between editions, not lettering
            rows = np.bincount(ys - ys.min())
            bands, start = [], None
            for r, v in enumerate(list(rows) + [0]):
                if v and start is None:
                    start = r
                if not v and start is not None:
                    bands.append((start, r))
                    start = None
            keep = np.zeros(len(ys), bool)
            for a0, a1 in bands:
                sel = (ys - ys.min() >= a0) & (ys - ys.min() < a1)
                w = xs[sel].max() - xs[sel].min() + 1
                if sel.sum() / ((a1 - a0) * w) >= 0.05:  # lettering bands measured 0.09 to 0.39, the outline 0.027
                    keep |= sel
            ys, xs = ys[keep], xs[keep]
        if len(xs):
            out[ids[k]] = [round(xs.min() / Wd * 100, 2), round(ys.min() / H * 100, 2),
                           round((xs.max() + 1) / Wd * 100, 2), round((ys.max() + 1) / H * 100, 2)]
    return out


def pins_and_boxes(ids: list[str], ink: dict, flow: dict, query: dict | None = None) -> tuple[list, list, str]:
    """Pins (tip at the lettering's left edge, halfway down) and hover boxes in the order of ids.

    Each bubble takes its Inkscape box (query), else its ink box, else its flow box moved by the page's median offset
    between ink and flow boxes of the bubbles that have both (on the 120 pages that offset ran from -8% to +3% of the
    page width). A bubble with no box gets None in both lists, so the page keeps its other pins. The third value
    names the sources used, joined by "+": query, ink, flow; "none" when no bubble has a box.
    """
    query = query or {}
    both = [i for i in ids if ink.get(i) and flow.get(i)]
    med = lambda v: sorted(v)[len(v) // 2]
    dx = med([ink[i][0] - flow[i][0] for i in both]) if both else 0.0
    dy = med([(ink[i][1] + ink[i][3]) / 2 - (flow[i][1] + flow[i][3]) / 2 for i in both]) if both else 0.0
    clip = lambda v: round(max(0.0, min(100.0, v)), 2)
    out, used = [], []
    for i in ids:
        if query.get(i):
            out.append(query[i]); used.append("query")
        elif ink.get(i):
            out.append(ink[i]); used.append("ink")
        elif flow.get(i):
            x0, y0, x1, y1 = flow[i]
            out.append([clip(x0 + dx), clip(y0 + dy), clip(x1 + dx), clip(y1 + dy)]); used.append("flow")
        else:
            out.append(None)
    src = "+".join(k for k in ("query", "ink", "flow") if k in used) or "none"
    return ([[b[0], round((b[1] + b[3]) / 2, 2)] if b else None for b in out],
            [[b[0], b[1], round(b[2] - b[0], 2), round(b[3] - b[1], 2)] if b else None for b in out], src)
