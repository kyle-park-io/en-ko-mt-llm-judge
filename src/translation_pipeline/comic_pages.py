"""Speech-bubble text from Pepper&Carrot page SVGs (studies/comic-image-translation).

Pepper&Carrot keeps each language's lettering as an Inkscape SVG per page, with the
text elements sorted in reading order ("XML texts need to be sorted in SVGs", the
project's 0_transcripts/SVG-to-TXT-util.py usage note). Translators copy the English
file, so a bubble keeps its element id across languages; pages are aligned by id.
This module is written from the SVG format, not copied from that GPL-3.0 tool.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass

TEXT_TAGS = {"flowRoot", "text"}
LINE_TAGS = {"flowPara", "tspan"}


@dataclass(frozen=True)
class Bubble:
    id: str
    lines: tuple[str, ...]

    @property
    def text(self) -> str:
        return " ".join(self.lines)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def bubbles(svg: bytes | str) -> list[Bubble]:
    """Non-empty text elements in document order. Nested text elements are not counted twice."""
    root = ET.fromstring(svg)
    found: list[Bubble] = []

    def walk(el: ET.Element) -> None:
        if _local(el.tag) in TEXT_TAGS:
            lines = tuple(
                c.text.strip() for c in el.iter() if _local(c.tag) in LINE_TAGS and c.text and c.text.strip()
            )
            if lines:
                found.append(Bubble(el.get("id") or f"#{len(found)}", lines))
            return
        for child in el:
            walk(child)

    walk(root)
    return found


def align(source: list[Bubble], target: list[Bubble]) -> list[tuple[Bubble, Bubble]] | None:
    """Pairs in source order when both pages hold the same set of bubble ids, else None."""
    by_id = {b.id: b for b in target}
    if len(by_id) != len(target) or {b.id for b in source} != set(by_id):
        return None
    return [(b, by_id[b.id]) for b in source]
