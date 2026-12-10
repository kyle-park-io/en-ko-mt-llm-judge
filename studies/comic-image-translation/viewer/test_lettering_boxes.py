"""The result viewer takes each pin from the inked lettering, and a missing one from the SVG text region moved by the page offset."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lettering_boxes import pins_and_boxes  # noqa: E402

IDS = ["a", "b"]
INK = {"a": [10.0, 20.0, 30.0, 24.0], "b": [50.0, 60.0, 70.0, 66.0]}
FLOW = {"a": [9.0, 19.0, 31.0, 25.0], "b": [49.0, 59.0, 71.0, 67.0]}


def test_ink_when_every_bubble_has_ink():
    marks, boxes, src = pins_and_boxes(IDS, INK, FLOW)
    assert src == "ink"
    assert marks == [[10.0, 22.0], [50.0, 63.0]]
    assert boxes == [[10.0, 20.0, 20.0, 4.0], [50.0, 60.0, 20.0, 6.0]]


def test_missing_ink_takes_the_flow_box_moved_by_the_page_offset():
    flow = {"a": [7.0, 18.0, 29.0, 22.0], "b": [47.0, 58.0, 69.0, 64.0]}  # flow sits 3 left and 2 up of the ink
    marks, boxes, src = pins_and_boxes(IDS, {"a": INK["a"], "b": None}, flow)
    assert src == "ink+flow"
    assert marks[0] == [10.0, 22.0]
    assert boxes[1] == [50.0, 60.0, 22.0, 6.0]


def test_flow_as_is_when_no_bubble_has_ink():
    marks, _, src = pins_and_boxes(IDS, {}, FLOW)
    assert src == "flow"
    assert marks == [[9.0, 22.0], [49.0, 63.0]]


def test_a_bubble_without_any_box_keeps_the_other_pins():
    marks, boxes, src = pins_and_boxes(IDS, {"a": INK["a"]}, {})
    assert src == "ink"
    assert marks == [[10.0, 22.0], None]
    assert boxes[1] is None


def test_no_pins_when_no_bubble_has_a_box():
    assert pins_and_boxes(IDS, {}, {}) == ([None, None], [None, None], "none")


def test_inkscape_box_comes_first():
    query = {"a": [11.0, 21.0, 29.0, 23.0]}
    marks, boxes, src = pins_and_boxes(IDS, INK, FLOW, query)
    assert src == "query+ink"
    assert marks[0] == [11.0, 22.0]
    assert boxes[1] == [50.0, 60.0, 20.0, 6.0]
