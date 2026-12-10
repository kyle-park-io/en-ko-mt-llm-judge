from translation_pipeline.rules import Rule, apply_layer, apply_link_map, apply_rule, fix_particle


def test_particle_follows_the_new_last_letter():
    assert fix_particle("레이어", "이 ") == "가 "       # 계층이 -> 레이어가
    assert fix_particle("레이어", "은") == "는"
    assert fix_particle("볼트", "으로") == "로"
    assert fix_particle("맨틀", "으로") == "로"         # final ㄹ takes 로
    assert fix_particle("레이어 1", "를") == "을"       # 1 is read 일
    assert fix_particle("레이어 2", "을") == "를"       # 2 is read 이
    assert fix_particle("Vault", "는") == "는"          # Latin letters: left alone


def test_glossary_rewrites_term_and_particle_but_not_urls():
    rule = Rule("계층", "레이어", "glossary")
    text = "실행 계층이 분리됩니다 https://example.com/계층이"
    assert apply_rule(text, rule) == "실행 레이어가 분리됩니다 https://example.com/계층이"


def test_link_map_replaces_only_known_posts():
    link_map = {"111": "https://x.com/0xMantleKR/status/999"}
    text = "보기: https://x.com/Mantle_Official/status/111 와 https://x.com/Mantle_Official/status/222"
    assert apply_link_map(text, link_map) == (
        "보기: https://x.com/0xMantleKR/status/999 와 https://x.com/Mantle_Official/status/222")


def test_layer_reports_the_parts_that_fired():
    out, fired = apply_layer("L2 계층은 https://x.com/i/status/111", {"111": "K"},
                             [Rule(r"\bL([12])(?![0-9A-Za-z])", r"레이어 \1", "glossary"),
                              Rule("계층", "레이어", "glossary")])
    assert out == "레이어 2 레이어는 K"
    assert fired[0] == "link" and len(fired) == 3


def test_standard_rules_fire_before_a_korean_particle():
    # Python treats Hangul as word characters, so a trailing \b never matches before 는 or 가.
    from pathlib import Path
    from translation_pipeline.rules import load_rules
    rules = load_rules(Path(__file__).parents[1] / "studies/translation-quality-evaluation/rules/herald-standard.toml")
    out, _ = apply_layer("Mantle RWA Day가 열리고 Mantle DeFi Vault는 L2를 씁니다", {}, rules)
    assert out == "맨틀 RWA 데이가 열리고 맨틀 디파이 볼트는 레이어 2를 씁니다"
