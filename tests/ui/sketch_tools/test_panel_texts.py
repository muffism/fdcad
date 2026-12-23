"""Short texts at the top of the sketch panel."""

from __future__ import annotations

from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Sketch
from tests.ui.sketch_tools.p2_helpers import canvas_of


def test_the_same_problem_is_said_once(qtbot: QtBot) -> None:
    sk = Sketch()
    sk.add_line(0, 0, 20, 7)  # two open ends
    canvas, panel = canvas_of(qtbot, sk)
    assert len(canvas.edit.status().issues) == 2
    assert panel.issues.text().count("The contour is open here") == 1
