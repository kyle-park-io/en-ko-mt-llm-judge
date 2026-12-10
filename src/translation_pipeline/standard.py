"""Checks for the channel's term standard (rules/herald-standard.toml, decided 2026-12-03).

Each check counts places where a text breaks one item of the standard. Moved here from
measure_standard.py so the scoring of new engines uses the same checks.
"""
import collections
import re

from translation_pipeline.rules import STATUS_LINK, URL

CHECKS = {
    "1_mantle_latin": re.compile(r"\bMantle (?=[A-Z])"),
    "1_latin_after_맨틀": re.compile(r"맨틀 (?:[A-Z]{2,}[0-9]* )*[A-Z][a-z][A-Za-z]*"),
    "2_l1_l2": re.compile(r"\bL[12](?![0-9A-Za-z])"),
    "3_cta": re.compile(r"확인할 수 있습니다(?=\s*:)|세부[^.\n:]*?에서 확인할 수 있습니다"),
}
NAMES = [*CHECKS, "4_link"]


def violations(text: str, link_map: dict[str, str]) -> collections.Counter:
    plain = URL.sub(" ", text)
    v = collections.Counter({k: len(rx.findall(plain)) for k, rx in CHECKS.items()})
    v["4_link"] = sum(m.group(1) in link_map and "0xMantleKR" not in m.group(0) for m in STATUS_LINK.finditer(text))
    return v
