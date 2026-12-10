"""Experiment C2: the direction switch of studies/comic-image-translation (en-ko default, ko-en new)."""
import json
import sys
from argparse import Namespace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studies" / "comic-image-translation"))

import judge_pages  # noqa: E402
import make_degradations  # noqa: E402
import page_cases  # noqa: E402
import translate_pages  # noqa: E402
import wipo_pages  # noqa: E402
from page_cases import EN_KO, KO_EN, Page  # noqa: E402

PAGE = Page("ep01_x", "E01P01", ["Hello.", "Bye."], ["안녕.", "잘 가."])


class FakeReply:
    text = "[]"
    seconds = 1.0
    cost_usd = 0.01


def test_default_direction_is_en_ko_and_numbered_is_unchanged():
    assert page_cases.DIRECTIONS["en-ko"] is EN_KO
    assert PAGE.numbered() == "English lettering:\n1. Hello.\n2. Bye.\n\nKorean lettering:\n1. 안녕.\n2. 잘 가."
    assert PAGE.numbered(["하이"]) == "English lettering:\n1. Hello.\n2. Bye.\n\nKorean lettering:\n1. 하이"
    assert PAGE.source_image() == PAGE.image


def test_ko_en_numbered_puts_korean_first_and_english_as_the_translation():
    assert PAGE.numbered(direction=KO_EN) == "Korean lettering:\n1. 안녕.\n2. 잘 가.\n\nEnglish lettering:\n1. Hello.\n2. Bye."
    assert PAGE.numbered(["Hi"], KO_EN) == "Korean lettering:\n1. 안녕.\n2. 잘 가.\n\nEnglish lettering:\n1. Hi"
    assert PAGE.source_image(KO_EN) == PAGE.image_kr and "img-kr" in str(PAGE.image_kr)
    assert PAGE.official_items(KO_EN) == PAGE.en and PAGE.official_items(EN_KO) == PAGE.kr


def test_en_ko_judge_prompt_pieces_are_the_original_constants():
    for c in ("text", "image", "blank"):
        assert judge_pages.intro_for(EN_KO, c) is judge_pages.INTRO[c]
    assert judge_pages.ask_for(EN_KO) is judge_pages.ASK
    assert judge_pages.r3_lines_for(EN_KO) is judge_pages.R3_LINES
    assert "Report every error in the Korean" in judge_pages.ASK and "<Korean item number>" in judge_pages.ASK


@pytest.mark.parametrize("condition", ["text", "image", "blank"])
def test_ko_en_judge_prompt_pieces_name_english_as_the_translation(condition):
    intro = judge_pages.intro_for(KO_EN, condition)
    assert "Korean lettering" in intro and "English" in intro and "Korean translation" not in intro
    ask = judge_pages.ask_for(KO_EN)
    assert "every error in the English" in ask and "<English item number>" in ask and "Korean" not in ask
    r3 = judge_pages.r3_lines_for(KO_EN)
    assert "each English item to the Korean it translates" in r3 and "each Korean item" not in r3


def run_judge_one(monkeypatch, tmp_path, direction, judge, condition="image", variant="official"):
    seen = {}

    def fake_ask(prompt, *, model, system=None, images=None):
        seen.update(prompt=prompt, images=images)
        return FakeReply()

    monkeypatch.setattr(judge_pages, "ask", fake_ask)
    monkeypatch.setattr(judge_pages, "RAW", tmp_path)
    monkeypatch.setattr(judge_pages, "WORK", tmp_path)
    monkeypatch.setattr(page_cases, "WORK", tmp_path)
    page = Page("ep01_x", "E01P01", ["Hello.", "Bye."], ["안녕.", "잘 가."])
    monkeypatch.setattr(Page, "image", property(lambda self: tmp_path / "img" / "a.jpg"))
    monkeypatch.setattr(Page, "image_kr", property(lambda self: tmp_path / "img-kr" / "a.jpg"))
    for name in ("img", "img-kr"):
        (tmp_path / name).mkdir(exist_ok=True)
        (tmp_path / name / "a.jpg").write_bytes(b"\xff\xd8" + bytes([0xFF, 0xC0, 0, 17, 8, 0, 4, 0, 6]) + b"\0" * 20)
    d = direction
    t = {"page": page, "variant": variant, "condition": condition, "run": 1, "item": "",
         "korean": page.official_items(d)}
    judge_pages.judge_one(t, Namespace(judge=judge, direction=d.key), "m")
    return seen


def test_judge_one_en_ko_prompt_and_image_are_unchanged(monkeypatch, tmp_path):
    seen = run_judge_one(monkeypatch, tmp_path, EN_KO, "claude-r3")
    p = seen["prompt"]
    assert p.endswith(f"{PAGE.numbered()}\n\n{judge_pages.ASK}")
    assert judge_pages.R3_LINES in p and judge_pages.INTRO["image"] in p
    assert seen["images"]["page.jpg"].parent.name == "img"


def test_judge_one_ko_en_uses_korean_page_and_english_translation(monkeypatch, tmp_path):
    seen = run_judge_one(monkeypatch, tmp_path, KO_EN, "claude-r3")
    p = seen["prompt"]
    assert judge_pages.R3_LINES_KO_EN in p and judge_pages.R3_LINES not in p
    assert p.endswith(f"{PAGE.numbered(direction=KO_EN)}\n\n{judge_pages.ASK_KO_EN}")
    assert seen["images"]["page.jpg"].parent.name == "img-kr"
    assert "Report every error in the Korean" not in p


def test_judge_one_ko_en_blank_image_is_made_in_its_own_folder(monkeypatch, tmp_path):
    seen = run_judge_one(monkeypatch, tmp_path, KO_EN, "claude", condition="blank")
    assert seen["images"]["page.jpg"].parent.name == "blank-kr" or "blank-kr" in str(seen["images"]["page.jpg"])


def test_ko_en_result_paths_are_apart_from_en_ko(monkeypatch):
    monkeypatch.delenv("C2_RESULTS", raising=False)
    monkeypatch.delenv("C2_RAW", raising=False)
    assert EN_KO.results == page_cases.RESULTS and EN_KO.translations == page_cases.TRANSLATIONS
    assert EN_KO.degradations == page_cases.DEGRADATIONS
    assert KO_EN.results == page_cases.RESULTS / "ko-en"
    assert KO_EN.translations == page_cases.RESULTS / "ko-en" / "translations"
    assert KO_EN.degradations == page_cases.RESULTS / "ko-en" / "degradations"
    assert KO_EN.raw != EN_KO.raw and KO_EN.blank_dir != EN_KO.blank_dir
    monkeypatch.setenv("C2_RESULTS", "/scratch/r")
    assert KO_EN.results == Path("/scratch/r") and EN_KO.results == page_cases.RESULTS


def test_set_direction_moves_judge_output_files(monkeypatch):
    for name in ("OUT", "R2_FILE", "R3_FILE", "RAW"):
        monkeypatch.setattr(judge_pages, name, getattr(judge_pages, name))
    monkeypatch.delenv("C2_RESULTS", raising=False)
    judge_pages.set_direction(KO_EN)
    assert judge_pages.OUT == page_cases.RESULTS / "ko-en" / "judge-detection.csv"
    assert judge_pages.R3_FILE == page_cases.RESULTS / "ko-en" / "judge-detection-r3.csv"


def test_tasks_for_ko_en_judges_engines_and_official_english(monkeypatch, tmp_path):
    monkeypatch.setenv("C2_RESULTS", str(tmp_path))
    (tmp_path / "translations" / "claude-text").mkdir(parents=True)
    (tmp_path / "translations" / "claude-text" / "E01P01.json").write_text(
        json.dumps({"page": "E01P01", "engine": "claude-text", "english": ["Hi.", "See you."]}))
    args = Namespace(translations="claude-text,claude-image,official", repeat=3, judge="claude-r3", direction="ko-en")
    todo = judge_pages.tasks_for([PAGE], args, set())
    got = {(t["variant"], t["run"]): t["korean"] for t in todo}
    assert got[("engine:claude-text", 1)] == ["Hi.", "See you."]
    assert got[("engine:official", 3)] == PAGE.en
    assert not any(v == "engine:claude-image" for v, _ in got) and len(todo) == 6
    done = {(PAGE.page, "claude-r3", "image", "engine:official", "1")}
    assert len(judge_pages.tasks_for([PAGE], args, done)) == 5


def test_tasks_for_default_direction_reads_the_original_folders():
    args = Namespace(translations="official", repeat=1, judge="claude-r3")  # no direction attribute: old callers
    todo = judge_pages.tasks_for([PAGE], args, set())
    assert [t["korean"] for t in todo] == [PAGE.kr]


def test_translate_prompts_follow_direction():
    assert "from English into Korean" in translate_pages.TASK
    assert "from Korean into English" in translate_pages.TASK_KO_EN and "Korean item" in translate_pages.TASK_KO_EN
    assert "Korean" not in translate_pages.TASK_KO_EN.replace("Korean into English", "").replace("Korean item", "")
    assert set(translate_pages.INTRO_KO_EN) == {"claude-text", "claude-image"}
    assert "honorifics" not in translate_pages.INTRO_KO_EN["claude-image"]
    assert "honorifics" in translate_pages.INTRO["claude-image"]  # en-ko text unchanged


def test_degradation_prompt_follows_direction():
    kwargs = dict(numbered="X", kind="k", description="d")
    en_ko = make_degradations.PROMPT.format(**kwargs)
    ko_en = make_degradations.PROMPT_KO_EN.format(**kwargs)
    assert "an English comic page" in en_ko and "Change exactly one Korean item" in en_ko and '"korean"' in en_ko
    assert "a Korean comic page" in ko_en and "Change exactly one English item" in ko_en
    assert '"english"' in ko_en and '"korean"' not in ko_en and "official English translation" in ko_en


def test_wipo_translate_one_ko_en(monkeypatch, tmp_path):
    cases, pages = tmp_path / "cases", tmp_path / "pages"
    for lang, items in (("ko", ["안녕", "잘 가"]), ("en", ["Hello", "Bye"])):
        (cases / lang).mkdir(parents=True)
        (cases / lang / "01.json").write_text(json.dumps({"items": items}, ensure_ascii=False))
    (pages / "ko").mkdir(parents=True)
    (pages / "ko" / "01.jpg").write_bytes(b"x")
    seen = {}

    class Reply(FakeReply):
        text = '["Hi", "Bye"]'

    def fake_ask(prompt, *, model, images=None, **_):
        seen.update(prompt=prompt, images=images)
        return Reply()

    monkeypatch.setattr(wipo_pages, "CASES", cases)
    monkeypatch.setattr(wipo_pages, "PAGES", pages)
    monkeypatch.setattr(wipo_pages, "ask", fake_ask)
    monkeypatch.setenv("C2_RESULTS", str(tmp_path / "res"))
    msg = wipo_pages.translate_one("claude-image", "01", KO_EN)
    assert "from Korean into English" in seen["prompt"] and "1. 안녕" in seen["prompt"]
    assert seen["images"]["page.jpg"] == pages / "ko" / "01.jpg"
    out = json.loads((tmp_path / "res" / "translations-wipo" / "claude-image" / "01.json").read_text())
    assert out["english"] == ["Hi", "Bye"] and "korean" not in out
    assert "이미 있음" in wipo_pages.translate_one("claude-image", "01", KO_EN) and msg
