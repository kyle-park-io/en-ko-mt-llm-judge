"""Character error rate for transcriptions (studies/comic-image-translation, experiment C)."""

from __future__ import annotations

import re


TYPOGRAPHY = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2026": "..."})


def normalize(text: str) -> str:
    """Case, line breaks and typographic quotes or ellipses do not count: lettering breaks lines to
    fit the bubble, and a reader cannot tell a curly quote from a straight one in the drawn font."""
    return re.sub(r"\s+", " ", text.translate(TYPOGRAPHY)).strip().casefold()


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(reference: list[str], hypothesis: list[str]) -> float:
    """Edits over reference characters, with the texts joined in reading order, so order errors count."""
    ref = "\n".join(normalize(t) for t in reference)
    hyp = "\n".join(normalize(t) for t in hypothesis)
    return edit_distance(ref, hyp) / max(len(ref), 1)


def cer_unordered(reference: list[str], hypothesis: list[str]) -> float:
    """CER with both item lists sorted, so reading order does not count. The SVG element order is
    not always the reading order (Pepper&Carrot E08P04 on 2026-12-03 lists the second bubble first)."""
    return cer(sorted(normalize(t) for t in reference), sorted(normalize(t) for t in hypothesis))
