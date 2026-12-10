"""The locked environment imports every engine and metric library (decision 0004).

skills docs/VERSION-CHOICE.md criterion 7: only a combination that ran its tests is pinned.
"""
import sys


def test_python_is_3_12():
    # unbabel-comet 2.2.7 needs numpy<2, whose wheels stop at cp312.
    assert sys.version_info[:2] == (3, 12)


def test_engine_and_metric_libraries_import():
    import comet  # noqa: F401
    import ctranslate2  # noqa: F401
    import google.genai  # noqa: F401
    import sentencepiece  # noqa: F401
    import torch  # noqa: F401
    import transformers

    assert transformers.__version__.startswith("4.")


def test_chrf_of_identical_text_is_100():
    import sacrebleu

    score = sacrebleu.corpus_chrf(["맨틀 볼트가 출시되었습니다."], [["맨틀 볼트가 출시되었습니다."]])
    assert round(score.score, 6) == 100.0
