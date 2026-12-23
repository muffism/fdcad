"""Escape, Undo and Redo reach the sketch while its panel has the keyboard."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QPushButton, QSpinBox, QWidget
from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Circle, Sketch
from fdcad.core.units import UnitSystem
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from fdcad.ui.sketch_tools.panel import SketchPanel
from tests.ui.sketch_tools.p2_helpers import edit_of, ui_click

CTRL = Qt.KeyboardModifier.ControlModifier


Pair = tuple[SketchCanvas, SketchPanel]


@pytest.fixture
def pattern(qtbot: QtBot) -> Iterator[Pair]:
    sketch = Sketch()
    sketch.add_circle(0.0, 22.0, 5.0)
    canvas = SketchCanvas(edit_of(sketch), UnitSystem.MM)
    panel = SketchPanel(canvas)
    window = QWidget()  # both in one window, as in the app, so they share the keyboard
    row = QHBoxLayout(window)
    row.addWidget(panel)
    row.addWidget(canvas, 1)
    qtbot.addWidget(window)
    window.resize(900, 700)
    window.show()
    qtbot.waitUntil(canvas.isVisible)
    canvas.set_tool("circular_pattern")
    # The top of the circle: the panel may still take its width, which moves the canvas
    # sideways, and the side of the circle is only a few pixels from its edge.
    ui_click(qtbot, canvas, (0.0, 27.0))
    assert canvas.tool is not None and canvas.tool.busy
    yield canvas, panel  # keeps the window alive


def _circles(canvas: SketchCanvas) -> int:
    return len([e for e in canvas.edit.sketch.entities.values() if isinstance(e, Circle)])


def test_undo_and_redo_after_a_panel_button(qtbot: QtBot, pattern: Pair) -> None:
    canvas, panel = pattern
    button = panel.findChild(QPushButton, "tool_make")
    button.setFocus()
    button.click()
    made = _circles(canvas)
    assert made > 1
    qtbot.keyClick(button, Qt.Key.Key_Z, CTRL)
    assert _circles(canvas) == 1
    qtbot.keyClick(button, Qt.Key.Key_Y, CTRL)
    assert _circles(canvas) == made


@pytest.mark.parametrize("kind", [QPushButton, QCheckBox])
def test_escape_on_a_panel_control_acts_on_the_tool(
    qtbot: QtBot, pattern: Pair, kind: type[QWidget]
) -> None:
    canvas, panel = pattern
    control = next(w for w in panel.findChildren(kind) if w.isVisible() and w.isEnabled())
    control.setFocus()
    qtbot.keyClick(control, Qt.Key.Key_Escape)
    assert canvas.tool is not None and not canvas.tool.busy
    assert canvas.window().focusWidget() is canvas


def test_escape_in_a_field_leaves_the_field_first(qtbot: QtBot, pattern: Pair) -> None:
    canvas, panel = pattern
    field = next(w for w in panel.findChildren(QSpinBox) if w.isVisible())
    field.setFocus()
    assert canvas.window().focusWidget() is not canvas
    qtbot.keyClick(field.lineEdit(), Qt.Key.Key_Escape)
    assert canvas.tool is not None and canvas.tool.busy
    focus = canvas.window().focusWidget()
    assert focus is canvas
    qtbot.keyClick(focus, Qt.Key.Key_Escape)
    assert not canvas.tool.busy
