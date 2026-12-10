from translation_pipeline.grading import EXAMPLES, contents, parse, passes, score


def test_paper_examples_parse_to_their_errors():
    errors = parse(EXAMPLES[0][4])
    assert [(e.severity, e.category, e.span) for e in errors] == [
        ("major", "accuracy/mistranslation", "involvement"),
        ("major", "accuracy/omission", "the account holder"),
        ("minor", "fluency/grammar", "wäre"),
        ("minor", "fluency/register", "dir")]
    assert score(errors) == -12 and not passes(errors)


def test_no_error_answer_passes_and_garbage_is_none():
    assert parse("Critical:\nno-error\nMajor:\nno-error\nMinor:\nno-error\n") == []
    assert parse("I cannot grade this.") is None
    assert passes(parse("**Critical:**\nno-error\n**Major:**\nno-error\n**Minor:**\n- style/awkward - \"x\"\n"))


def test_contents_are_three_examples_then_the_case():
    turns = contents("English", "Korean", "src", "tgt")
    assert [t["role"] for t in turns] == ["user", "model"] * 3 + ["user"]
    assert "```tgt```" in turns[-1]["parts"][0]["text"]


def test_flat_prompt_keeps_the_examples_and_ends_on_the_case():
    from translation_pipeline.grading import flat_prompt
    p = flat_prompt("English", "Korean", "src", "tgt")
    assert p.count("MQM annotations:") == 4 and p.rstrip().endswith("MQM annotations:")
    assert p.index('"involvement"') < p.index("```tgt```")


def test_markdown_bold_and_explanations_are_parsed():
    answer = ('MQM annotations:\n\n**Critical:**\nno-error\n\n**Major:**\n- accuracy/mistranslation - "세부 조건" '
              '(The source says "details")\n\n**Minor:**\n- **accuracy/mistranslation** - "허물어 왔습니다"\n')
    errors = parse(answer)
    assert [(e.severity, e.category, e.span) for e in errors] == [
        ("major", "accuracy/mistranslation", "세부 조건"), ("minor", "accuracy/mistranslation", "허물어 왔습니다")]


def test_commentary_under_a_severity_heading_is_not_an_error():
    answer = ('Critical:\nno-error\nMajor:\nno-error\nMinor:\nstyle/awkward - "가"\n'
              'overall assessment: the translation is accurate\n\nNotes:\n- accuracy/omission - "나" was fine\n')
    errors = parse(answer)
    assert [(e.category, e.span) for e in errors] == [("style/awkward", "가")]
