from translation_pipeline.comic_pages import Bubble, align, bubbles

SVG = """<svg xmlns="http://www.w3.org/2000/svg">
  <flowRoot id="empty"><flowRegion><rect width="10" height="10"/></flowRegion><flowPara></flowPara></flowRoot>
  <flowRoot id="a"><flowRegion><rect width="10" height="10"/></flowRegion>
    <flowPara>...and the last</flowPara><flowPara>touch.</flowPara></flowRoot>
  <g><text id="b"><tspan>SHH</tspan></text></g>
</svg>"""


def test_bubbles_keep_document_order_and_skip_empty():
    assert bubbles(SVG) == [Bubble("a", ("...and the last", "touch.")), Bubble("b", ("SHH",))]
    assert bubbles(SVG)[0].text == "...and the last touch."


def test_align_by_id_in_source_order():
    en = [Bubble("a", ("hi",)), Bubble("b", ("SHH",))]
    kr = [Bubble("b", ("쉿",)), Bubble("a", ("안녕",))]
    assert [(s.id, t.text) for s, t in align(en, kr)] == [("a", "안녕"), ("b", "쉿")]


def test_align_refuses_pages_with_different_bubbles():
    assert align([Bubble("a", ("hi",))], [Bubble("a", ("안녕",)), Bubble("c", ("더",))]) is None
    assert align([Bubble("a", ("hi",))], [Bubble("a", ("안녕",)), Bubble("a", ("또",))]) is None
