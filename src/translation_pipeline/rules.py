"""Rules-and-code layer: the same post-processing on any engine's Korean output (decision 0003).

Three parts, in this order:
1. link map: a link to a main-account post becomes the link to its Korean-account post;
2. glossary: fixed term spellings, with the Korean particle after the term re-chosen;
3. fixed phrases: the channel's call-to-action wording before a link.
URLs are never rewritten by parts 2 and 3.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

URL = re.compile(r"https?://\S+")
STATUS_LINK = re.compile(r"https?://(?:www\.)?(?:x|twitter)\.com/(?:[A-Za-z0-9_]+|i/web|i)/status/(\d+)")

# Particle pairs: (after a final consonant, after a vowel). Longer forms first.
PARTICLES = [("으로", "로"), ("이나", "나"), ("이랑", "랑"), ("과", "와"), ("이", "가"), ("은", "는"), ("을", "를")]
# Whether the Korean reading of a final digit ends in a consonant: 영 일 이 삼 사 오 육 칠 팔 구.
DIGIT_FINAL = {"0": True, "1": True, "2": False, "3": True, "4": False, "5": False, "6": True, "7": True, "8": True, "9": False}


def final_consonant(word: str) -> tuple[bool, bool] | None:
    """(has final consonant, final is ㄹ) for the last letter, or None when it cannot be told."""
    ch = word.rstrip()[-1:]
    if not ch:
        return None
    if "가" <= ch <= "힣":
        jong = (ord(ch) - 0xAC00) % 28
        return jong != 0, jong == 8
    if ch in DIGIT_FINAL:
        return DIGIT_FINAL[ch], ch in "178"
    return None


def fix_particle(word: str, rest: str) -> str:
    """Re-choose the particle at the start of `rest` to agree with the last letter of `word`."""
    fc = final_consonant(word)
    if fc is None:
        return rest
    has_final, is_rieul = fc
    for with_final, without in PARTICLES:
        for form in (with_final, without):
            if rest.startswith(form):
                if (with_final, without) == ("으로", "로"):
                    want = without if (not has_final or is_rieul) else with_final
                else:
                    want = with_final if has_final else without
                return want + rest[len(form):]
    return rest


@dataclass
class Rule:
    pattern: str
    replacement: str
    kind: str  # "glossary" or "phrase"
    learned_from: str = ""
    regex: re.Pattern = field(init=False)

    def __post_init__(self):
        self.regex = re.compile(self.pattern)


def load_rules(path: Path) -> list[Rule]:
    data = tomllib.loads(path.read_text())
    return [Rule(r["pattern"], r["replacement"], kind, r.get("learned_from", ""))
            for kind in ("glossary", "phrase") for r in data.get(kind, [])]


def _apply_outside_urls(text: str, fn) -> str:
    out, last = [], 0
    for m in URL.finditer(text):
        out.append(fn(text[last:m.start()]))
        out.append(m.group(0))
        last = m.end()
    out.append(fn(text[last:]))
    return "".join(out)


def apply_rule(text: str, rule: Rule) -> str:
    def sub(segment: str) -> str:
        parts, last = [], 0
        for m in rule.regex.finditer(segment):
            new = m.expand(rule.replacement)
            parts.append(segment[last:m.start()] + new)
            last = m.end()
            if rule.kind == "glossary":
                fixed = fix_particle(new, segment[last:last + 2])
                parts.append(fixed)
                last += 2
        parts.append(segment[last:])
        return "".join(parts)

    return _apply_outside_urls(text, sub)


def apply_link_map(text: str, link_map: dict[str, str]) -> str:
    """Replace a status link whose post id has a Korean-account post in `link_map`."""
    return STATUS_LINK.sub(lambda m: link_map.get(m.group(1), m.group(0)), text)


def apply_layer(text: str, link_map: dict[str, str], rules: list[Rule]) -> tuple[str, list[str]]:
    """Run all three parts; return the text and the names of the parts that changed it."""
    fired = []
    new = apply_link_map(text, link_map)
    if new != text:
        fired.append("link")
    text = new
    for rule in rules:
        new = apply_rule(text, rule)
        if new != text:
            fired.append(f"{rule.kind}:{rule.pattern}")
        text = new
    return text, fired
