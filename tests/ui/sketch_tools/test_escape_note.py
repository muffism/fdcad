"""Escape in a tool: the status bar names the step it goes back to."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Sketch
from tests.core.features.test_features import rect
from tests.ui.sketch_tools.p2_helpers import canvas_of, pos, ui_click


@pytest.mark.parametrize("name", ["offset", "mirror", "linear_pattern", "circular_pattern"])
@pytest.mark.parametrize("way", ["escape", "right click"])
def test_the_status_bar_asks_for_curves_again(qtbot: QtBot, name: str, way: str) -> None:
    sketch = Sketch()
    rect(sketch, 0, 0, 30, 20)
    canvas, _panel = canvas_of(qtbot, sketch)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool(name)
    canvas.setFocus()
    first = notes[-1]
    ui_click(qtbot, canvas, (15.0, 0.0))
    tool = canvas.tool
    assert tool is not None and tool.busy
    if way == "escape":
        qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    else:
        qtbot.mouseClick(canvas, Qt.MouseButton.RightButton, pos=pos(canvas, (5.0, 10.0)))
    assert canvas.tool is tool and not tool.busy
    assert notes[-1] == first


def test_the_note_of_a_typed_size_goes_with_the_shape(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool("line")
    canvas.setFocus()
    first = notes[-1]
    ui_click(qtbot, canvas, (0.0, 0.0))
    qtbot.keyClicks(canvas, "2")
    assert canvas.values.box is not None
    qtbot.keyClick(canvas.values.box.edit, Qt.Key.Key_Return)
    assert "Move to set the direction" in notes[-1]
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert notes[-1] == first


def test_the_note_of_a_typed_size_goes_after_the_click_that_places_it(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool("corner_rectangle")
    canvas.setFocus()
    first = notes[-1]
    ui_click(qtbot, canvas, (0.0, 0.0))
    qtbot.keyClicks(canvas, "2")
    assert canvas.values.box is not None
    qtbot.keyClick(canvas.values.box.edit, Qt.Key.Key_Return)
    assert "Type the height" in notes[-1]
    ui_click(qtbot, canvas, (10.0, 12.0))
    assert canvas.tool is not None and not canvas.tool.busy
    assert notes[-1] == first


@pytest.mark.parametrize("enter", [True, False])
def test_a_note_about_a_removed_relation_stays(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, enter: bool
) -> None:
    canvas, _panel = canvas_of(qtbot)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.set_tool("circle")
    canvas.setFocus()
    ui_click(qtbot, canvas, (0.0, 0.0))
    monkeypatch.setattr(canvas.edit, "replace_weak", lambda: "Removed horizontal on e4.")
    qtbot.keyClicks(canvas, "9")
    assert canvas.values.box is not None
    if enter:
        qtbot.keyClick(canvas.values.box.edit, Qt.Key.Key_Return)
    else:
        ui_click(qtbot, canvas, (10.0, 12.0))
    assert canvas.edit.sketch.dimensions
    assert notes[-1] == "Removed horizontal on e4."
