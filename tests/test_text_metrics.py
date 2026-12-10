from translation_pipeline.text_metrics import cer, cer_unordered, edit_distance, normalize


def test_edit_distance():
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("", "abc") == 3


def test_normalize_ignores_case_and_line_breaks():
    assert normalize("...and the LAST\n touch.") == "...and the last touch."


def test_cer_counts_order_errors():
    ref = ["SHH", "PLOP"]
    assert cer(ref, ["shh", "plop"]) == 0
    assert cer(ref, ["PLOP", "SHH"]) > 0
    assert cer(ref, []) == 1.0


def test_normalize_maps_typographic_quotes_and_ellipses():
    assert normalize("\u2026 they\u2019ll come \u2026") == "... they'll come ..."


def test_cer_unordered_ignores_reading_order():
    assert cer_unordered(["SHH", "PLOP"], ["PLOP", "SHH"]) == 0
