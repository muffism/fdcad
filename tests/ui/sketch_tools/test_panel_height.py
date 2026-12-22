"""The sketch panel scrolls instead of making the window taller (D2933)."""

from __future__ import annotations

from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Sketch
from tests.ui.sketch_tools.p2_helpers import canvas_of


def test_a_long_tool_panel_does_not_ask_for_a_tall_window(qtbot: QtBot) -> None:
    """Offset with the values of the new curve asked for a window over 930 px tall."""
    sketch = Sketch()
    line = sketch.add_line(0, 0, 40, 0)
    canvas, panel = canvas_of(qtbot, sketch)
    canvas.set_tool("offset")
    assert panel.minimumSizeHint().height() < 400
    canvas.set_tool(None)
    canvas.selection = [line]
    canvas.selection_changed.emit()
    assert panel.minimumSizeHint().height() < 400
