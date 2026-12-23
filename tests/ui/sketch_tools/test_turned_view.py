"""Sketches on back and left faces are shown the right way up (D2934)."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from pytestqt.qtbot import QtBot

from fdcad.core.features.datum import plane_at
from fdcad.core.sketch.model import Arc, Circle, Sketch
from fdcad.core.units import UnitSystem
from fdcad.ui.main_window.sketch_mode import upside_down
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from tests.ui.sketch_tools.p2_helpers import edit_of


@pytest.mark.parametrize(
    ("normal", "turned"),
    [
        ((0, 0, 1), False),  # front
        ((0, 0, -1), True),  # back
        ((1, 0, 0), False),  # right
        ((-1, 0, 0), True),  # left
        ((0, 1, 0), False),  # top
        ((0, -1, 0), False),  # bottom
        ((0, 0.3, -1), True),  # a back face that leans
        ((0, 1, -0.02), False),  # a top face that is almost level
    ],
)
def test_which_faces_are_turned(normal: tuple[float, float, float], turned: bool) -> None:
    plane = plane_at((0, 0, 0), normal)
    assert upside_down(plane) is turned
    up = plane.ax3().YDirection().Y() * (-1 if turned else 1)
    assert up > -0.5  # the model's up is never down on screen


def _canvas(qtbot: QtBot) -> SketchCanvas:
    sk = Sketch()
    centre, a, b = sk.add_point(10, 5), sk.add_point(16, 5), sk.add_point(10, 11)
    sk.entities["arc"] = Arc("arc", centre, a, b)
    other = sk.add_point(-20, 0)
    sk.entities["circle"] = Circle("circle", other, 4.0)
    canvas = SketchCanvas(edit_of(sk), UnitSystem.MM)
    qtbot.addWidget(canvas)
    canvas.resize(800, 600)
    canvas.show()
    canvas.fit()
    return canvas


def test_the_whole_view_is_half_turned(qtbot: QtBot) -> None:
    canvas = _canvas(qtbot)
    before = canvas.to_screen((10, 5))
    canvas.turned = True
    after = canvas.to_screen((10, 5))
    assert after.x() == pytest.approx(800 - before.x())
    assert after.y() == pytest.approx(600 - before.y())
    back = canvas.to_sketch(after)
    assert back == pytest.approx((10, 5))
    assert canvas.pick(canvas.to_screen((-16, 0))) == "circle"
    # A pan moves the drawing with the hand.
    qtbot.mousePress(canvas, Qt.MouseButton.MiddleButton, pos=after.toPoint())
    qtbot.mouseMove(canvas, (after + QPointF(50, 20)).toPoint())
    qtbot.mouseRelease(canvas, Qt.MouseButton.MiddleButton)
    moved = canvas.to_screen((10, 5))
    assert (moved - after).x() == pytest.approx(50, abs=1.5)
    assert (moved - after).y() == pytest.approx(20, abs=1.5)


def test_an_arc_is_drawn_where_it_is(qtbot: QtBot) -> None:
    canvas = _canvas(qtbot)
    canvas.turned = True
    image = QImage(800, 600, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setPen(QColor("black"))
    canvas._draw_arc(painter, (10, 5), 6.0, 0.0, math.pi / 2)
    painter.end()

    def dark(angle: float) -> bool:
        p = canvas.to_screen((10 + 6 * math.cos(angle), 5 + 6 * math.sin(angle)))
        x, y = round(p.x()), round(p.y())
        return any(
            image.pixelColor(x + i, y + j).lightness() < 128
            for i in range(-2, 3)
            for j in range(-2, 3)
        )

    assert dark(math.pi / 4) and not dark(5 * math.pi / 4)
