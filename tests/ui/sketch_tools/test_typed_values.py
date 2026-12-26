"""Values typed in the sketch canvas (TOOL_SPEC T15.5 to T15.7, T15.9)."""

from __future__ import annotations

import dataclasses
import math

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QLineEdit, QSpinBox, QWidget
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Param
from fdcad.core.sketch.model import Arc, Circle, Line, Point, Sketch
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from fdcad.ui.sketch_tools.panel import SketchPanel
from fdcad.ui.sketch_tools.typed_values import option_display, parse_option, value_options
from tests.core.features.test_features import rect
from tests.ui.sketch_tools.p2_helpers import NONE, canvas_of, pos, ui_click

#: Sketch tools with a length, angle or count field, and where to click first.
TOOLS = {
    "offset": (15.0, 0.0),
    "fillet": (15.0, 0.0),
    "chamfer": (15.0, 0.0),
    "linear_pattern": (15.0, 0.0),
    "circular_pattern": (15.0, 0.0),
    "polygon": (60.0, 40.0),
}


def _rectangle() -> Sketch:
    s = Sketch()
    rect(s, 0, 0, 30, 20)
    return s


def _open(qtbot: QtBot, name: str) -> tuple[SketchCanvas, SketchPanel]:
    canvas, panel = canvas_of(qtbot, _rectangle())
    canvas.set_tool(name)
    canvas.setFocus()
    ui_click(qtbot, canvas, TOOLS[name])
    return canvas, panel


def _label_pos(canvas: SketchCanvas, key: str) -> QPoint:
    rect_ = next(r for k, r, _t in canvas.values.labels() if k == key)
    return rect_.center().toPoint()


@pytest.mark.parametrize("name", list(TOOLS))
def test_the_tool_shows_its_values_beside_the_first_pick(qtbot: QtBot, name: str) -> None:
    canvas, _panel = _open(qtbot, name)
    tool = canvas.tool
    keys = [k for k, _r, _t in canvas.values.labels()]
    assert keys and keys == [o.key for o in value_options(tool)]
    for key, _rect, text in canvas.values.labels():
        opt = next(o for o in value_options(tool) if o.key == key)
        assert text.endswith(option_display(opt, float(getattr(tool, key)), canvas.units))


@pytest.mark.parametrize("name", list(TOOLS))
def test_typing_a_digit_opens_the_box_and_enter_keeps_the_tool(qtbot: QtBot, name: str) -> None:
    canvas, panel = _open(qtbot, name)
    tool = canvas.tool
    first = canvas.values.labels()[0][0]
    qtbot.keyClick(canvas, Qt.Key.Key_4)
    box = canvas.values.box
    assert box is not None and canvas.values.key == first
    assert box.text() == "4"
    qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    assert canvas.values.box is None
    opt = next(o for o in value_options(tool) if o.key == first)
    expected, _error = parse_option(opt, "4", canvas.units)
    assert getattr(tool, first) == pytest.approx(expected)
    assert canvas.tool is tool  # the tool keeps going
    field = panel.findChild(QWidget, f"tool_{first}")  # the panel field shows it too
    assert field is not None
    if isinstance(field, QSpinBox):
        assert field.value() == expected
    else:
        assert isinstance(field, QLineEdit)
        shown, _error = parse_option(opt, field.text(), canvas.units)
        assert shown == pytest.approx(expected)


@pytest.mark.parametrize("name", list(TOOLS))
def test_clicking_a_label_and_escape_restores(qtbot: QtBot, name: str) -> None:
    canvas, _panel = _open(qtbot, name)
    tool = canvas.tool
    key = canvas.values.labels()[0][0]
    before = getattr(tool, key)
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, NONE, _label_pos(canvas, key))
    box = canvas.values.box
    assert box is not None and canvas.values.key == key
    box.edit.setText("7")
    qtbot.mouseClick(box.rebuild, Qt.MouseButton.LeftButton)  # applied, box stays
    assert getattr(tool, key) != before
    qtbot.keyClick(box, Qt.Key.Key_Escape)
    assert canvas.values.box is None
    assert getattr(tool, key) == before


@pytest.mark.parametrize("name", ["chamfer", "linear_pattern", "circular_pattern"])
def test_tab_moves_to_the_next_label(qtbot: QtBot, name: str) -> None:
    canvas, _panel = _open(qtbot, name)
    keys = [k for k, _r, _t in canvas.values.labels()]
    assert len(keys) >= 2
    canvas.values.open_option(keys[0])
    box = canvas.values.box
    assert box is not None
    qtbot.keyClick(box.edit, Qt.Key.Key_Tab)
    assert canvas.values.key == keys[1]
    assert canvas.values.box is not None
    qtbot.keyClick(canvas.values.box.edit, Qt.Key.Key_Backtab)
    assert canvas.values.key == keys[0]


def test_a_count_must_be_a_whole_number(qtbot: QtBot) -> None:
    canvas, _panel = _open(qtbot, "linear_pattern")
    tool = canvas.tool
    canvas.values.open_option("count1", "2.5")
    box = canvas.values.box
    assert box is not None
    qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    assert canvas.values.box is box and box.edit.property("error") is True
    assert tool.count1 != 2.5
    box.edit.setText("1000")
    qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    assert canvas.values.box is box  # out of range
    box.edit.setText("3")
    qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    assert tool.count1 == 3 and isinstance(tool.count1, int)


def test_offset_distance_typed_in_the_canvas_locks_like_the_panel(qtbot: QtBot) -> None:
    canvas, panel = _open(qtbot, "offset")
    tool = canvas.tool
    assert not tool.locked
    canvas.values.open_option("distance", "=2*3")
    box = canvas.values.box
    assert box is not None
    qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    assert tool.distance == pytest.approx(6.0) and tool.locked
    edit = panel.findChild(QLineEdit, "tool_distance")
    assert edit is not None and edit.text() == "6mm"


def test_no_labels_before_there_is_something_to_preview(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot, _rectangle())
    canvas.set_tool("polygon")
    assert canvas.values.labels() == []


# Sizes typed while drawing (T15.6) ----------------------------------------------------------


def _type(qtbot: QtBot, canvas: SketchCanvas, text: str) -> None:
    for ch in text:
        if canvas.values.box is None:
            qtbot.keyClicks(canvas, ch)
        else:
            qtbot.keyClicks(canvas.values.box.edit, ch)


def _enter(qtbot: QtBot, canvas: SketchCanvas) -> None:
    target = canvas.values.box.edit if canvas.values.box is not None else canvas
    qtbot.keyClick(target, Qt.Key.Key_Return)


def _move(qtbot: QtBot, canvas: SketchCanvas, at: tuple[float, float]) -> None:
    qtbot.mouseMove(canvas, pos(canvas, at))


def _dims(canvas: SketchCanvas) -> list[tuple[str, str, float]]:
    return [(d.type, d.param.expr, d.param.value) for d in canvas.edit.sketch.dimensions]


def test_enter_places_a_line_where_the_preview_points_and_the_chain_goes_on(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (12.0, 9.0))
    _type(qtbot, canvas, "25")
    _enter(qtbot, canvas)  # one Enter, no click (D2950)
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len(lines) == 1
    assert canvas.edit.sketch.xy(lines[0].p2) == pytest.approx((20.0, 15.0), abs=0.2)
    assert _dims(canvas) == [("distance", "25", pytest.approx(25.0))]
    assert canvas.tool is not None and canvas.tool.busy and not canvas.tool.locks
    again = QKeyEvent(QEvent.Type.ShortcutOverride, Qt.Key.Key_Return, NONE)
    again.ignore()
    canvas.event(again)
    assert again.isAccepted()  # Enter twice out of habit is not Repeat Last Command
    _enter(qtbot, canvas)
    assert canvas.tool is not None and canvas.tool.busy
    again.ignore()
    canvas.event(again)
    assert not again.isAccepted()  # a third one is
    _move(qtbot, canvas, (20.0, 30.0))  # the next segment starts at the end
    _type(qtbot, canvas, "10")
    _enter(qtbot, canvas)
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len(lines) == 2
    assert canvas.edit.sketch.xy(lines[1].p2) == pytest.approx((20.0, 25.0), abs=0.4)


def test_with_no_direction_yet_the_typed_length_waits_for_the_cursor(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _type(qtbot, canvas, "25")
    assert canvas.values.box is not None and canvas.values.box.text() == "25"
    _enter(qtbot, canvas)
    assert canvas.values.box is None
    assert canvas.tool is not None and len(canvas.tool.clicks) == 1
    assert "Move to set the direction" in notes[-1]
    _move(qtbot, canvas, (3.0, 40.0))  # the direction still follows the cursor
    end = canvas.tool.cursor.xy
    assert math.hypot(*end) == pytest.approx(25.0)
    ui_click(qtbot, canvas, (3.0, 40.0))
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len(lines) == 1
    a, b = canvas.edit.sketch.xy(lines[0].p1), canvas.edit.sketch.xy(lines[0].p2)
    assert math.dist(a, b) == pytest.approx(25.0, abs=1e-6)
    assert _dims(canvas) == [("distance", "25", pytest.approx(25.0))]
    canvas.undo()  # the line and its dimension are one step
    assert not canvas.edit.sketch.dimensions
    assert not [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]


def test_enter_places_a_circle_with_its_radius(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("circle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (5.0, 5.0))
    _move(qtbot, canvas, (9.0, 5.0))
    _type(qtbot, canvas, "8")
    _enter(qtbot, canvas)
    circles = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Circle)]
    assert len(circles) == 1
    assert canvas.edit.sketch.radius(circles[0].id) == pytest.approx(8.0)
    assert _dims(canvas) == [("radius", "8", pytest.approx(8.0))]


def test_rectangle_takes_width_then_height(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 10.0))
    _type(qtbot, canvas, "30")
    _enter(qtbot, canvas)
    assert canvas.values.key == "size:height"  # asks for the height next
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)  # the last size places it (D2950)
    assert not canvas.tool.busy
    sk = canvas.edit.sketch
    lines = [e for e in sk.entities.values() if isinstance(e, Line)]
    assert len(lines) == 4
    ends = [sk.xy(p) for ln in lines for p in (ln.p1, ln.p2)]
    assert max(x for x, _y in ends) - min(x for x, _y in ends) == pytest.approx(30.0)
    assert max(y for _x, y in ends) - min(y for _x, y in ends) == pytest.approx(20.0)
    assert sorted(e for _t, e, _v in _dims(canvas)) == ["20", "30"]


def test_tab_switches_between_width_and_height(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("center_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 10.0))
    _type(qtbot, canvas, "12")
    box = canvas.values.box
    assert box is not None
    qtbot.keyClick(box.edit, Qt.Key.Key_Tab)
    assert canvas.values.key == "size:height"
    assert canvas.tool.locks["width"].value == pytest.approx(12.0)
    _move(qtbot, canvas, (2.0, 7.0))
    assert canvas.tool.cursor.x == pytest.approx(6.0)  # half the width from the centre


def test_center_arc_radius_is_kept_and_dimensioned(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("center_arc")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (5.0, 0.0))
    _type(qtbot, canvas, "10")
    _enter(qtbot, canvas)
    assert len(canvas.tool.clicks) == 2  # the start point lands on the typed radius (D2950)
    assert canvas.tool.clicks[1].xy == pytest.approx((10.0, 0.0))
    _enter(qtbot, canvas)  # Enter again does not end the arc before it has a sweep
    assert len(canvas.tool.clicks) == 2
    _move(qtbot, canvas, (5.0, 5.0))
    ui_click(qtbot, canvas, (0.0, 9.0))
    arcs = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Arc)]
    assert len(arcs) == 1
    assert canvas.edit.sketch.radius(arcs[0].id) == pytest.approx(10.0, abs=1e-6)
    assert _dims(canvas) == [("radius", "10", pytest.approx(10.0))]


def test_slot_length_and_width(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("slot")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 0.0))
    _type(qtbot, canvas, "40")
    _enter(qtbot, canvas)
    assert canvas.tool.clicks[1].xy == pytest.approx((40.0, 0.0))
    _move(qtbot, canvas, (20.0, 3.0))
    _type(qtbot, canvas, "10")
    _enter(qtbot, canvas)
    assert not canvas.tool.busy
    found = sorted(_dims(canvas))
    assert found == [
        ("diameter", "10", pytest.approx(10.0)),
        ("distance", "40", pytest.approx(40.0)),
    ]


def test_a_wrong_size_keeps_the_box_red(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _type(qtbot, canvas, "-3")
    box = canvas.values.box
    assert box is not None
    _enter(qtbot, canvas)
    assert canvas.values.box is box and box.edit.property("error") is True
    assert not canvas.tool.locks
    qtbot.keyClick(box, Qt.Key.Key_Escape)
    assert canvas.values.box is None and not canvas.tool.locks


def test_typing_before_the_first_click_does_nothing(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("line")
    canvas.setFocus()
    qtbot.keyClicks(canvas, "5")
    assert canvas.values.box is None


def test_a_rectangle_needs_no_move_and_a_click_overrules_the_empty_height(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    for size in ("30", "20"):  # typed right after the click
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    assert sorted(e for _t, e, _v in _dims(canvas)) == ["20", "30"]
    ui_click(qtbot, canvas, (40.0, 0.0))
    _move(qtbot, canvas, (50.0, 10.0))
    _type(qtbot, canvas, "12")
    _enter(qtbot, canvas)
    assert "height" in notes[-1]
    notes.clear()
    ui_click(qtbot, canvas, (50.0, 10.0))  # the height comes from the mouse
    assert canvas.values.box is None and not canvas.tool.busy
    assert not any("Enter a value" in n for n in notes)
    assert sorted(e for _t, e, _v in _dims(canvas)) == ["12", "20", "30"]


def test_a_click_with_a_wrong_size_in_the_box_draws_nothing(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("circle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (9.0, 5.0))
    _type(qtbot, canvas, "=nope")
    ui_click(qtbot, canvas, (12.0, 5.0))
    assert canvas.values.box is not None and canvas.values.box.edit.property("error") is True
    assert not [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Circle)]


def test_shift_tab_leaves_the_empty_height_for_the_width(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _type(qtbot, canvas, "30")
    _enter(qtbot, canvas)
    assert canvas.values.box is not None
    qtbot.keyClick(canvas.values.box.edit, Qt.Key.Key_Backtab)
    assert canvas.values.key == "size:width"
    assert canvas.values.box is not None and canvas.values.box.text() == "30"


@pytest.mark.parametrize(
    ("name", "clicks", "count"),
    [
        ("centerline", [(0.0, 0.0)], 1),
        ("midpoint_line", [(0.0, 0.0)], 1),
        ("center_rectangle", [(0.0, 0.0)], 2),
        ("three_point_corner_rectangle", [(0.0, 0.0), (20.0, 0.0)], 1),
        ("three_point_center_rectangle", [(0.0, 0.0), (20.0, 0.0)], 1),
        ("parallelogram", [(0.0, 0.0), (20.0, 0.0)], 1),
    ],
)
def test_the_last_typed_size_places_every_shape(
    qtbot: QtBot, name: str, clicks: list[tuple[float, float]], count: int
) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool(name)
    canvas.setFocus()
    for at in clicks:
        ui_click(qtbot, canvas, at)
    _move(qtbot, canvas, (22.0, -9.0))
    for _k in range(count):
        _type(qtbot, canvas, "14")
        _enter(qtbot, canvas)
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert lines and len(_dims(canvas)) == count
    ys = [canvas.edit.sketch.xy(p)[1] for ln in lines for p in (ln.p1, ln.p2)]
    assert min(ys) < -1.0  # on the side of the cursor
    canvas.undo()  # the shape and its sizes are one step
    assert not [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]


@pytest.mark.parametrize("corner", [(9.0, 9.0), (-9.0, 9.0), (9.0, -9.0), (-9.0, -9.0)])
def test_typed_sizes_of_a_rectangle_stand_outside_it(
    qtbot: QtBot, corner: tuple[float, float]
) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, corner)
    for size in ("40", "30"):
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    sk = canvas.edit.sketch
    ends = [sk.xy(p) for e in sk.entities.values() if isinstance(e, Line) for p in (e.p1, e.p2)]
    xs, ys = [x for x, _y in ends], [y for _x, y in ends]
    for dim in sk.dimensions:
        x, y = canvas.to_sketch(canvas.label_at(dim.id))
        assert not (min(xs) < x < max(xs) and min(ys) < y < max(ys))
        assert math.dist((x, y), (sum(xs) / len(xs), sum(ys) / len(ys))) < 40


def test_a_typed_slot_length_stands_clear_of_the_slot(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("slot")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 0.0))
    for size in ("40", "20"):
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    length = next(d for d in canvas.edit.sketch.dimensions if d.type == "distance")
    x, y = canvas.to_sketch(canvas.label_at(length.id))
    assert x == pytest.approx(20.0, abs=0.1) and y == pytest.approx(-16.0, abs=0.1)


@pytest.mark.parametrize("typed_close", [False, True])
def test_closing_a_loop_of_typed_lengths_does_not_over_define(
    qtbot: QtBot, typed_close: bool
) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    steps = [((9, 0), "60"), ((60, 9), "12"), ((30, 12), "48"), ((12, 30), "28"), ((5, 40), "12")]
    for at, size in steps:
        _move(qtbot, canvas, at)
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    if typed_close:
        _move(qtbot, canvas, (0.0, 20.0))
        _type(qtbot, canvas, "40")
        _enter(qtbot, canvas)
    else:
        ui_click(qtbot, canvas, (0.0, 0.0))
    result = canvas.edit.result
    assert result is not None and not result.redundant and not result.conflicting
    assert canvas.edit.status().display == "full"
    sk = canvas.edit.sketch
    last = [e for e in sk.entities.values() if isinstance(e, Line)][-1]
    assert sk.xy(last.p2) == pytest.approx((0.0, 0.0), abs=1e-6)
    assert sk.xy(last.p1) == pytest.approx((0.0, 40.0), abs=1e-6)  # still upright
    assert not canvas.open_ends() and not canvas.tool.busy  # joined, and the chain is done
    canvas.undo()  # one step
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len(lines) == 5


def _outline(
    qtbot: QtBot,
    steps: list[tuple[tuple[float, float], str]],
    canvas: SketchCanvas | None = None,
) -> SketchCanvas:
    """An outline from the origin: typed sides, then a click on the start."""
    canvas = canvas or canvas_of(qtbot)[0]
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    for at, size in steps:
        _move(qtbot, canvas, at)
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    ui_click(qtbot, canvas, (0.0, 0.0))
    return canvas


def test_the_closing_side_stays_upright_when_a_length_changes(qtbot: QtBot) -> None:
    """D3020: the last side leaned, because its direction had given way to the lengths."""
    canvas = _outline(qtbot, [((9, 0), "60"), ((60, 9), "20"), ((30, 20), "60")])
    sk = canvas.edit.sketch
    assert [d.driving for d in sk.dimensions] == [True, True, False]
    assert canvas.edit.status().display == "full"
    canvas.edit.set_dimension("d1", Param("80", 80.0))
    canvas.changed()
    last = [e for e in sk.entities.values() if isinstance(e, Line)][-1]
    assert sk.xy(last.p1) == pytest.approx((0.0, 20.0), abs=1e-6)
    assert sk.dimensions[2].param.value == pytest.approx(80.0)  # it measures the new length


def test_the_note_names_the_length_that_only_measures(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    shown: list[str] = []
    canvas.status_message.connect(shown.append)
    _outline(qtbot, [((9, 0), "60"), ((60, 9), "20"), ((30, 20), "60")], canvas)
    assert "already gives the length 60" in shown[-1]
    canvas.undo()  # the same step: the length drives again
    assert all(d.driving for d in canvas.edit.sketch.dimensions)


def test_a_line_across_a_finished_outline_takes_no_length_away(qtbot: QtBot) -> None:
    """Its direction gives way, as before: the outline was closed already (D2952)."""
    sk = Sketch()
    corners = [(0, 0), (20, 0), (20, 10), (40, 10), (40, 0), (60, 0), (60, 30), (0, 30)]
    sides = [sk.add_line(*a, *b) for a, b in zip(corners, corners[1:] + corners[:1], strict=True)]
    for lid, after in zip(sides, sides[1:] + sides[:1], strict=True):
        one, two = sk.entities[lid], sk.entities[after]
        assert isinstance(one, Line) and isinstance(two, Line)
        sk.relate("coincident", one.p2, two.p1)
        sk.relate("horizontal" if sk.xy(one.p1)[1] == sk.xy(one.p2)[1] else "vertical", lid)
    for lid, size in zip(sides[:7], (20, 10, 20, 10, 20, 30, 60), strict=True):
        if lid != sides[6]:
            sk.dimension("distance", [lid], Param(f"{size}", float(size)))
    canvas, _panel = canvas_of(qtbot, sk)
    canvas.set_tool("line")
    ui_click(qtbot, canvas, (20.0, 0.0))
    ui_click(qtbot, canvas, (40.0, 0.0))
    assert all(d.driving for d in canvas.edit.sketch.dimensions)
    assert not canvas.edit.result.redundant  # type: ignore[union-attr]


def test_typed_lengths_of_a_chain_do_not_cover_each_other(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    for at, size in [((9, 0), "60"), ((60, 9), "12"), ((30, 12), "48")]:
        _move(qtbot, canvas, at)
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    dims = canvas.edit.sketch.dimensions
    places = [canvas.to_sketch(canvas.label_at(d.id)) for d in dims]
    assert places[1][0] > 60  # beside the short side, away from the first line
    assert places[2][1] > 12  # above the third line, so it leaves the 60 free


def test_enter_and_click_give_the_same_line_towards_a_point(qtbot: QtBot) -> None:
    """The cursor is on a point near horizontal: Enter made the line horizontal."""
    ends = []
    for enter in (True, False):
        sketch = Sketch()
        sketch.add_point(0.0, 0.0)
        sketch.add_point(40.0, 1.0)
        canvas, _panel = canvas_of(qtbot, sketch)
        canvas.set_tool("line")
        canvas.setFocus()
        ui_click(qtbot, canvas, (0.0, 0.0))
        _move(qtbot, canvas, (40.0, 1.0))
        _type(qtbot, canvas, "=30+30")
        if enter:
            _enter(qtbot, canvas)
        else:
            ui_click(qtbot, canvas, (40.0, 1.0))
        sk = canvas.edit.sketch
        (line,) = [e for e in sk.entities.values() if isinstance(e, Line)]
        ends.append(sk.xy(line.p2))
        assert "horizontal" not in [r.type for r in sk.relations]
    assert ends[0] == pytest.approx(ends[1])
    assert ends[0][1] == pytest.approx(60.0 / math.hypot(40.0, 1.0), abs=1e-3)


@pytest.mark.parametrize("name", ["corner_rectangle", "center_rectangle"])
def test_typed_sizes_of_a_rounded_rectangle_are_its_outside(qtbot: QtBot, name: str) -> None:
    canvas, panel = canvas_of(qtbot)
    canvas.set_tool(name)
    canvas.set_tool_option("round", 3.0)
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (15.0, 12.0))
    _type(qtbot, canvas, "40")
    _enter(qtbot, canvas)
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)
    edit = canvas.edit
    edit.refresh()
    sk = edit.sketch

    def outside() -> tuple[float, float]:
        ends = [
            sk.xy(p)
            for e in sk.entities.values()
            if isinstance(e, Line) and not e.construction
            for p in (e.p1, e.p2)
        ]
        xs, ys = zip(*ends, strict=True)
        return max(xs) - min(xs), max(ys) - min(ys)

    assert outside() == pytest.approx((40.0, 20.0), abs=1e-6)
    assert edit.result is not None and edit.result.solved
    assert not edit.result.redundant and not edit.result.conflicting
    driving = {d.param.expr: d for d in sk.dimensions if d.driving}
    assert set(driving) == {"40", "20", "3mm"}
    # The texts stand outside the shape, below or above it and beside it.
    xs = [p.x for p in sk.entities.values() if isinstance(p, Point)]
    ys = [p.y for p in sk.entities.values() if isinstance(p, Point)]
    x, y = canvas.to_sketch(canvas.label_at(driving["40"].id))
    gap = 20.0 / canvas.scale  # as far as on a plain rectangle: clear of the side
    assert min(xs) < x < max(xs) and not min(ys) - gap <= y <= max(ys) + gap
    x, y = canvas.to_sketch(canvas.label_at(driving["20"].id))
    assert min(ys) < y < max(ys) and not min(xs) - gap <= x <= max(xs) + gap
    # The panel shows the same sizes.
    fields = panel.findChild(QWidget, "shape_values").fields
    assert (fields["width"].text(), fields["height"].text()) == ("40mm", "20mm")


def test_the_panel_sets_the_outside_of_a_rounded_rectangle(qtbot: QtBot) -> None:
    canvas, panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.set_tool_option("round", 2.0)
    ui_click(qtbot, canvas, (0.0, 0.0))
    ui_click(qtbot, canvas, (15.0, 12.0))
    values = panel.findChild(QWidget, "shape_values")
    values.fields["width"].setText("30")
    assert values.apply("width")
    assert values.fields["width"].text() == "30mm"
    xs = [p.x for p in canvas.edit.sketch.entities.values() if isinstance(p, Point)]
    assert max(xs) - min(xs) == pytest.approx(30.0, abs=1e-5)
    canvas.set_tool_option("round", 0.0)  # for the next rectangle, not for this one
    values.refresh()
    assert values.fields["width"].text() == "30mm"
    values.fields["width"].setText("4")
    assert not values.apply("width")
    assert "rounded corners do not fit" in values.fields["width"].toolTip()


@pytest.mark.parametrize("mode", ["centre", "overall"])
@pytest.mark.parametrize("kind", ["straight", "centre_straight"])
def test_a_typed_slot_with_add_dimensions_has_each_size_once(
    qtbot: QtBot, kind: str, mode: str
) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("slot")
    for key, value in (("kind", kind), ("add_dimensions", True), ("length_mode", mode)):
        canvas.set_tool_option(key, value)
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 0.0))
    _type(qtbot, canvas, "=10+10")
    _enter(qtbot, canvas)
    _move(qtbot, canvas, (5.0, 4.0))
    _type(qtbot, canvas, "0.25in")
    _enter(qtbot, canvas)
    dims = canvas.edit.sketch.dimensions
    assert sorted(d.param.expr for d in dims) == ["0.25in", "=10+10"]
    assert all(d.driving for d in dims)
    result = canvas.edit.result
    assert result is not None and not result.redundant


def test_add_dimensions_still_gives_the_slot_size_that_was_not_typed(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("slot")
    canvas.set_tool_option("add_dimensions", True)
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 0.0))
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)
    ui_click(qtbot, canvas, (5.0, 4.0))
    dims = canvas.edit.sketch.dimensions
    assert len(dims) == 2 and all(d.driving for d in dims)
    assert [d.param.value for d in dims if d.param.expr != "20"] == [pytest.approx(8.0, abs=0.3)]


@pytest.mark.parametrize("snapping", [True, False])
def test_a_typed_length_joins_a_point_only_with_snapping_on(qtbot: QtBot, snapping: bool) -> None:
    sketch = Sketch()
    there = sketch.add_point(20.0, 0.0)
    canvas, _panel = canvas_of(qtbot, sketch)
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    canvas.options = dataclasses.replace(canvas.options, snapping=snapping)
    _move(qtbot, canvas, (10.0, 0.0))
    assert canvas.tool is not None and canvas.tool.snapping is snapping
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)
    sk = canvas.edit.sketch
    (line,) = [e for e in sk.entities.values() if isinstance(e, Line)]
    assert sk.xy(line.p2) == pytest.approx((20.0, 0.0), abs=1e-6)
    joined = any(r.type == "coincident" and there in r.entities for r in sk.relations)
    assert joined is snapping


@pytest.mark.parametrize("turned", [False, True])
@pytest.mark.parametrize(
    "name",
    [
        "line",
        "centerline",
        "midpoint_line",
        "center_arc",
        "slot",
        "three_point_corner_rectangle",
        "three_point_center_rectangle",
        "parallelogram",
    ],
)
def test_no_enter_or_click_makes_up_a_direction(qtbot: QtBot, name: str, turned: bool) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.turned = turned
    canvas.set_tool(name)
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _type(qtbot, canvas, "1in")
    _enter(qtbot, canvas)
    tool = canvas.tool
    assert tool is not None
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    before = len(canvas.edit.sketch.entities)
    assert tool.cursor is not None and tool.cursor.xy == tool.clicks[0].xy  # nor the preview
    for _ in range(3):
        _enter(qtbot, canvas)
        assert len(tool.clicks) == 1 and "Move to set the direction" in notes[-1]
    ui_click(qtbot, canvas, (0.0, 0.0))  # nor does a click on the same spot
    assert len(tool.clicks) == 1 and "Move to set the direction" in notes[-1]
    assert len(canvas.edit.sketch.entities) == before
    (lock,) = tool.locks.values()
    assert lock.expr == "1in"
    _move(qtbot, canvas, (0.0, 12.0))
    _enter(qtbot, canvas)
    assert len(tool.clicks) != 1 or name in ("line", "centerline")  # placed: a chain goes on
    assert not tool.locks or len(tool.clicks) == 2


def _notes(canvas: SketchCanvas) -> list[str]:
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    return notes


def test_a_flat_parallelogram_is_not_thrown_away(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("parallelogram")
    canvas.setFocus()
    notes = _notes(canvas)
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (15.0, 0.0))
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)
    _move(qtbot, canvas, (30.0, 0.0))
    _type(qtbot, canvas, "10")
    _enter(qtbot, canvas)
    tool = canvas.tool
    assert tool is not None
    for step in ("typed", "enter", "click"):
        if step == "enter":
            _enter(qtbot, canvas)
        elif step == "click":
            ui_click(qtbot, canvas, (30.0, 0.0))
        assert len(tool.clicks) == 2 and set(tool.locks) == {"width", "height"}, step
        assert "Move away from the first side" in notes[-1], step
    _move(qtbot, canvas, (26.0, 8.0))
    _enter(qtbot, canvas)
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len(lines) == 4
    assert sorted(d.param.expr for d in canvas.edit.sketch.dimensions) == ["10", "20"]


@pytest.mark.parametrize("click", [False, True])
def test_an_arc_with_no_turn_is_not_thrown_away(qtbot: QtBot, click: bool) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("center_arc")
    canvas.setFocus()
    notes = _notes(canvas)
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (10.0, 0.0))
    _type(qtbot, canvas, "20")
    _enter(qtbot, canvas)
    _move(qtbot, canvas, (15.0, 0.0))
    if click:
        ui_click(qtbot, canvas, (15.0, 0.0))
    else:
        _enter(qtbot, canvas)
    tool = canvas.tool
    assert tool is not None and len(tool.clicks) == 2 and tool.locks
    assert "Move round the center" in notes[-1]
    _move(qtbot, canvas, (10.0, 10.0))
    _move(qtbot, canvas, (0.0, 15.0))
    _enter(qtbot, canvas)
    (arc,) = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Arc)]
    assert canvas.edit.sketch.radius(arc.id) == pytest.approx(20.0)


def test_a_rectangle_too_small_for_its_rounds_keeps_its_sizes(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.set_tool_option("round", 12.0)
    canvas.setFocus()
    notes = _notes(canvas)
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (15.0, 12.0))
    for size in ("40", "10"):
        _type(qtbot, canvas, size)
        _enter(qtbot, canvas)
    tool = canvas.tool
    assert tool is not None and len(tool.clicks) == 1 and set(tool.locks) == {"width", "height"}
    assert "Use a smaller radius" in notes[-1]
    found = canvas.edit.sketch.entities.values()
    assert not [e for e in found if isinstance(e, Line)] and not canvas.edit.can_undo
    canvas.set_tool_option("round", 3.0)
    _enter(qtbot, canvas)
    assert sorted(d.param.expr for d in canvas.edit.sketch.dimensions) == ["10", "3mm", "40"]


def test_a_locked_side_needs_no_cursor(qtbot: QtBot) -> None:
    """Only the height is typed: the cursor may be level with the first corner."""
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    tool = canvas.tool
    assert tool is not None
    tool.locks["height"] = Param("10", 10.0)
    ui_click(qtbot, canvas, (25.0, 0.0))
    assert [d.param.expr for d in canvas.edit.sketch.dimensions] == ["10"]


def test_escape_after_a_click_with_a_wrong_size_closes_only_the_box(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("circle")
    canvas.setFocus()
    notes = _notes(canvas)
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (9.0, 5.0))
    _type(qtbot, canvas, "=nope")
    ui_click(qtbot, canvas, (12.0, 5.0))
    box = canvas.values.box
    assert box is not None and canvas.window().focusWidget() is box.edit
    assert box.edit.selectedText() == "=nope"  # typing replaces it
    qtbot.keyClick(box.edit, Qt.Key.Key_Escape)
    assert canvas.values.box is None
    assert canvas.tool is not None and len(canvas.tool.clicks) == 1 and not canvas.tool.locks
    assert "nope" not in notes[-1]


def test_escape_in_the_canvas_closes_an_open_box_first(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool("circle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _type(qtbot, canvas, "=nope")
    canvas.setFocus()
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert canvas.values.box is None
    assert canvas.tool is not None and canvas.tool.busy
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert not canvas.tool.busy


@pytest.mark.parametrize("key", [Qt.Key.Key_Tab, Qt.Key.Key_Backtab])
@pytest.mark.parametrize("name", ["corner_rectangle", "center_rectangle"])
def test_an_empty_box_reached_with_tab_gives_way_to_a_click(
    qtbot: QtBot, name: str, key: Qt.Key
) -> None:
    canvas, _panel = canvas_of(qtbot)
    canvas.set_tool(name)
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (20.0, 12.0))
    _type(qtbot, canvas, "1in")
    box = canvas.values.box
    assert box is not None
    qtbot.keyClick(box.edit, key)
    assert canvas.values.key == "size:height"
    ui_click(qtbot, canvas, (20.0, 12.0))
    assert canvas.values.box is None and canvas.tool is not None and not canvas.tool.busy
    lines = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Line)]
    assert len([ln for ln in lines if not ln.construction]) == 4
    assert [e for _t, e, _v in _dims(canvas)] == ["1in"]
