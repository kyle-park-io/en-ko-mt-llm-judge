"""Selected pages and their aligned English and Korean bubbles, shared by the experiment scripts."""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from pathlib import Path

from translation_pipeline.comic_pages import bubbles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".work" / "comic"
RESULTS = HERE / "results"
# Derived from Pepper&Carrot (CC BY 4.0) and committed with attribution (cases/README.md), so the
# desktop that runs the open models gets them by git pull (PLAN.md 8).
DEGRADATIONS = HERE / "cases" / "degradations"
TRANSLATIONS = RESULTS / "translations"


@dataclass(frozen=True)
class Direction:
    """Which way the comic is translated. en-ko is the original study and every default; ko-en is
    experiment C2 (the official Korean edition is the source, the official English edition the
    reference). ko-en writes under results/ko-en/ so nothing of the en-ko results is overwritten;
    C2_RESULTS and C2_RAW move those two folders (the smoke test of C2 uses a scratch folder so its
    rows are not mistaken for finished pages)."""
    key: str
    source: str  # language name as the prompts say it ("English")
    target: str
    out_key: str  # JSON key that holds the translated or degraded items

    @property
    def results(self) -> Path:
        if self.key == "en-ko":
            return RESULTS
        return Path(os.environ.get("C2_RESULTS") or RESULTS / "ko-en")

    @property
    def raw(self) -> Path:
        """Raw judge replies (git-ignored)."""
        if self.key == "en-ko":
            return WORK / "outputs"
        return Path(os.environ.get("C2_RAW") or WORK / "outputs-ko-en")

    @property
    def translations(self) -> Path:
        return self.results / "translations"

    @property
    def degradations(self) -> Path:
        return DEGRADATIONS if self.key == "en-ko" else self.results / "degradations"

    @property
    def blank_dir(self) -> Path:
        return WORK / ("blank" if self.key == "en-ko" else "blank-kr")


EN_KO = Direction("en-ko", "English", "Korean", "korean")
KO_EN = Direction("ko-en", "Korean", "English", "english")
DIRECTIONS = {d.key: d for d in (EN_KO, KO_EN)}


@dataclass
class Page:
    episode: str
    page: str
    en: list[str]
    kr: list[str]

    @property
    def image(self) -> Path:
        return WORK / "img" / self.episode / f"{self.page}.jpg"

    @property
    def image_kr(self) -> Path:
        """The Korean edition's page (fetch_pages.py --kr-images), the source image of ko-en."""
        return WORK / "img-kr" / self.episode / f"{self.page}.jpg"

    def source_image(self, direction: Direction = EN_KO) -> Path:
        """The page image in the source language: what the translator and the judge look at."""
        return self.image if direction.key == "en-ko" else self.image_kr

    def source_items(self, direction: Direction = EN_KO) -> list[str]:
        return self.en if direction.key == "en-ko" else self.kr

    def official_items(self, direction: Direction = EN_KO) -> list[str]:
        """The official edition in the target language."""
        return self.kr if direction.key == "en-ko" else self.en

    def numbered(self, translation: list[str] | None = None, direction: Direction = EN_KO) -> str:
        """Source and target lettering, each numbered in its own reading order. Translators split
        and merge items, so the lists may differ in length; target item numbers are the positions
        the degradations and the judges refer to."""
        src = "\n".join(f"{i}. {t}" for i, t in enumerate(self.source_items(direction), 1))
        tgt = "\n".join(f"{i}. {t}" for i, t in enumerate(translation or self.official_items(direction), 1))
        return f"{direction.source} lettering:\n{src}\n\n{direction.target} lettering:\n{tgt}"


def names_for(page: Page) -> list[dict]:
    """The episode's localized names (cases/names.json) that occur in this page's English lettering."""
    path = HERE / "cases" / "names.json"
    names = json.loads(path.read_text()).get(page.episode, []) if path.exists() else []
    # A plain case-free substring test, as the round-2 judge used on 2026-12-04, so translators and
    # the judge see the same list. It also matches inside words ("Rea" in "reality"); whole-word
    # matching would miss "Ko" in "50 000Ko". Kept as is so round 2 stays comparable.
    text = " ".join(page.en).casefold()
    return [d for d in names if d["en"].casefold() in text]


def episode_number(episode: str) -> int:
    """The number in an episode folder name: 'ep07_The-Wish' -> 7."""
    return int(episode.split("_", 1)[0].removeprefix("ep"))


def prior_names_for(page: Page) -> list[dict]:
    """Track B1 (docs/program/PLAN.md 3): the names a running series already has when this episode
    is translated, taken only from earlier episodes' official Korean (cases/names.json). A later
    episode's rendering replaces an earlier one for the same English name. Matched against the page
    with the same case-free substring test as names_for, so the two conditions differ only in
    where the table comes from."""
    path = HERE / "cases" / "names.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    n = episode_number(page.episode)
    known: dict[str, tuple[str, str]] = {}
    for episode in sorted((e for e in table if episode_number(e) < n), key=episode_number):
        for d in table[episode]:
            known[d["en"].casefold()] = d["ko"], d["en"]
    text = " ".join(page.en).casefold()
    return [{"en": en, "ko": ko} for key, (ko, en) in known.items() if key in text]


def prior_table_for(page: Page) -> list[tuple[str, str]]:
    """The whole prior-episode table (English, Korean) for this page's episode, not only the names on
    the page: new_names.py shows it so the model lists only names the series does not have yet."""
    path = HERE / "cases" / "names.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    n = episode_number(page.episode)
    known: dict[str, tuple[str, str]] = {}
    for episode in sorted((e for e in table if episode_number(e) < n), key=episode_number):
        for d in table[episode]:
            known[d["en"].casefold()] = d["en"], d["ko"]
    return list(known.values())


def new_names_for(page: Page) -> list[dict]:
    """Question B2 next round: the renderings new_names.py chose for this episode's first-appearing
    names (results/new-names.json), matched with the same case-free substring test."""
    path = RESULTS / "new-names.json"
    names = json.loads(path.read_text()).get(page.episode, []) if path.exists() else []
    text = " ".join(page.en).casefold()
    return [d for d in names if d["en"].casefold() in text]


def selected_rows(limit: int = 0) -> list[dict]:
    """The selected pages; with a limit (the pilot), that many spread evenly over the list so the
    pilot does not take only the first episodes."""
    rows = [r for r in csv.DictReader((HERE / "cases" / "comic-pages.csv").open()) if r["selected"] == "1"]
    if limit and limit < len(rows):
        rows = [rows[i * len(rows) // limit] for i in range(limit)]
    return rows


def selected_pages(limit: int = 0) -> list[Page]:
    pages = []
    for r in selected_rows(limit):
        en, kr = ([b.text for b in bubbles((WORK / "svg" / r["episode"] / l / f"{r['page']}.svg").read_bytes())]
                  for l in ("en", "kr"))
        pages.append(Page(r["episode"], r["page"], en, kr))
    return pages


def json_in(reply: str, opener: str = "[") -> object:
    """The first complete JSON array or object in a reply that may wrap it in prose or a code fence.
    It reads one value from the first opener and ignores what follows: on 2026-12-04 two of 1,439
    replies added a second array or a note after the first, and a greedy match to the last closer
    could not be parsed."""
    decoder = json.JSONDecoder()
    start = reply.find(opener)
    while start != -1:
        try:
            return decoder.raw_decode(reply, start)[0]
        except json.JSONDecodeError:
            start = reply.find(opener, start + 1)
    raise ValueError(f"답에 JSON {opener}{'}' if opener == '{' else ']'}이 없습니다")
