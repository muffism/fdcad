"""Undo and redo while a shape is being drawn: the tool holds no deleted items."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Circle, Line
from fdcad.core.sketch.solver import SketchStatus
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from tests.ui.sketch_tools.p2_helpers import canvas_of, ui_click
from tests.ui.sketch_tools.test_typed_values import _enter, _move, _type


def _ends(canvas: SketchCanvas) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    sk = canvas.edit.sketch
    return [(sk.xy(e.p1), sk.xy(e.p2)) for e in sk.entities.values() if isinstance(e, Line)]


def _chain(qtbot: QtBot, turned: bool = False) -> SketchCanvas:
    canvas, _panel = canvas_of(qtbot)
    canvas.edit.sketch.add_point(0.0, 0.0, construction=True)
    canvas.turned = turned
    canvas.set_tool("line")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    _move(qtbot, canvas, (15.0, 0.0))
    return canvas


@pytest.mark.parametrize("turned", [False, True])
def test_a_typed_line_after_undo_keeps_its_length(qtbot: QtBot, turned: bool) -> None:
    canvas = _chain(qtbot, turned)
    _type(qtbot, canvas, "=10+10")
    _enter(qtbot, canvas)
    canvas.undo()
    assert not _ends(canvas)
    _move(qtbot, canvas, (20.0, 15.0))
    _type(qtbot, canvas, "1in")
    _enter(qtbot, canvas)
    ((start, end),) = _ends(canvas)
    assert start == pytest.approx((0.0, 0.0))
    assert end == pytest.approx((20.32, 15.24), abs=0.2)
    assert [d.param.expr for d in canvas.edit.sketch.dimensions] == ["1in"]
    result = canvas.edit.result
    assert result is not None and result.status is not SketchStatus.OVER and result.solved
    for r in canvas.edit.sketch.relations:
        assert len(set(r.entities)) == len(r.entities)


def test_undo_steps_back_along_the_chain_and_redo_forward(qtbot: QtBot) -> None:
    canvas = _chain(qtbot)
    for at in ((20.0, 0.0), (20.0, 15.0), (5.0, 25.0)):
        ui_click(qtbot, canvas, at)
    tool = canvas.tool
    assert tool is not None and len(_ends(canvas)) == 3
    canvas.undo()
    assert tool.clicks[0].xy == pytest.approx((20.0, 15.0))
    canvas.undo()
    assert tool.clicks[0].xy == pytest.approx((20.0, 0.0))
    canvas.redo()
    assert tool.clicks[0].xy == pytest.approx((20.0, 15.0))
    ui_click(qtbot, canvas, (45.0, 22.0))
    lines = _ends(canvas)
    assert len(lines) == 3
    assert lines[2][0] == pytest.approx((20.0, 15.0))
    ui_click(qtbot, canvas, (0.0, 0.0))  # the chain still knows where it began
    assert not tool.busy


def test_undo_does_not_bring_back_a_chain_that_was_ended(qtbot: QtBot) -> None:
    canvas = _chain(qtbot)
    ui_click(qtbot, canvas, (20.0, 0.0))
    ui_click(qtbot, canvas, (20.0, 15.0))
    tool = canvas.tool
    assert tool is not None
    canvas._cancel_tool()
    canvas.undo()
    assert canvas.tool is tool and not tool.busy


def test_a_click_on_an_undone_point_starts_over(qtbot: QtBot) -> None:
    """A circle centre placed on a line's end: undo removes the line, and the centre."""
    canvas = _chain(qtbot)
    ui_click(qtbot, canvas, (20.0, 0.0))
    canvas.set_tool("circle")
    ui_click(qtbot, canvas, (20.0, 0.0))
    tool = canvas.tool
    assert tool is not None and tool.busy
    canvas.undo()
    assert not tool.busy
    ui_click(qtbot, canvas, (5.0, 5.0))
    ui_click(qtbot, canvas, (15.0, 5.0))
    (circle,) = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Circle)]
    assert circle.radius == pytest.approx(10.0, abs=0.3)


def test_a_click_on_what_is_still_there_stays(qtbot: QtBot) -> None:
    canvas = _chain(qtbot)
    ui_click(qtbot, canvas, (20.0, 0.0))
    canvas.set_tool("circle")
    ui_click(qtbot, canvas, (0.0, 0.0))
    canvas.undo()
    assert canvas.tool is not None and canvas.tool.busy
    ui_click(qtbot, canvas, (0.0, 12.0))
    (circle,) = [e for e in canvas.edit.sketch.entities.values() if isinstance(e, Circle)]
    assert circle.radius == pytest.approx(12.0, abs=0.3)


@pytest.mark.parametrize("name", ["offset", "mirror", "linear_pattern", "circular_pattern"])
def test_undo_drops_a_picked_curve_that_is_gone(qtbot: QtBot, name: str) -> None:
    canvas = _chain(qtbot)
    ui_click(qtbot, canvas, (20.0, 0.0))
    canvas.set_tool(name)
    ui_click(qtbot, canvas, (10.0, 0.0))
    canvas.undo()
    tool = canvas.tool
    assert tool is not None
    tool.preview()
    ui_click(qtbot, canvas, (10.0, 20.0))
    canvas.grab()
    assert not _ends(canvas)


def test_undo_drops_a_dimension_pick_that_is_gone(qtbot: QtBot) -> None:
    canvas = _chain(qtbot)
    ui_click(qtbot, canvas, (20.0, 0.0))
    canvas.set_tool("dimension")
    ui_click(qtbot, canvas, (10.0, 0.0))
    assert canvas.dim_picks
    canvas.undo()
    assert not canvas.dim_picks
    ui_click(qtbot, canvas, (10.0, 12.0))
    assert not canvas.edit.sketch.dimensions
