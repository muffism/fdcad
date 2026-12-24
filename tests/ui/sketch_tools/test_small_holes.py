"""A small hole can be picked by its rim (D3023)."""

from __future__ import annotations

import math

from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Arc, Circle, Sketch
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from tests.ui.sketch_tools.p2_helpers import canvas_of, ui_click

R = 1.5  # 6 pixels at 4 pixels per mm, well inside the pick distance


def _hole(qtbot: QtBot) -> tuple[SketchCanvas, str, str]:
    sk = Sketch()
    hole = sk.add_circle(20.0, 10.0, R)
    circle = sk.entities[hole]
    assert isinstance(circle, Circle)
    canvas, _panel = canvas_of(qtbot, sk)
    return canvas, circle.center, hole


def test_the_rim_of_a_small_hole_can_be_picked(qtbot: QtBot) -> None:
    canvas, centre, hole = _hole(qtbot)
    assert canvas.tolerance > R
    assert canvas.pick(canvas.to_screen((20.0 + R, 10.0))) == hole
    assert canvas.pick(canvas.to_screen((20.0, 10.0 + R + 0.5))) == hole
    assert canvas.pick(canvas.to_screen((20.1, 10.0))) == centre


def test_the_nearest_of_two_rims_is_picked(qtbot: QtBot) -> None:
    canvas, _centre, hole = _hole(qtbot)
    wide = canvas.edit.sketch.add_circle(20.0, 10.0, 2.0 * R)
    canvas.edit.refresh()
    assert canvas.pick(canvas.to_screen((20.0 + 2.0 * R, 10.0))) == wide
    assert canvas.pick(canvas.to_screen((20.0 + R, 10.0))) == hole


def test_an_end_point_still_wins_over_its_arc(qtbot: QtBot) -> None:
    sk = Sketch()
    arc = sk.add_arc(20.0, 10.0, 8.0, 0.0, math.pi)
    canvas, _panel = canvas_of(qtbot, sk)
    curve = sk.entities[arc]
    assert isinstance(curve, Arc)
    x, y = sk.xy(curve.start)
    assert canvas.pick(canvas.to_screen((x, y + 1.0))) == curve.start


def test_smart_dimension_takes_the_hole_and_says_what_a_point_needs(qtbot: QtBot) -> None:
    canvas, centre, hole = _hole(qtbot)
    shown: list[str] = []
    canvas.status_message.connect(shown.append)
    canvas.set_tool("dimension")
    ui_click(qtbot, canvas, (20.0 + R, 10.0))
    assert canvas.dim_picks == [hole]
    ui_click(qtbot, canvas, (35.0, 20.0))
    assert [(d.type, d.entities) for d in canvas.edit.sketch.dimensions] == [("diameter", [hole])]
    canvas.set_tool(None)
    canvas.set_tool("dimension")
    ui_click(qtbot, canvas, (20.0, 10.0))
    assert canvas.dim_picks == [centre]
    ui_click(qtbot, canvas, (5.0, -20.0))
    assert "second item" in shown[-1]
