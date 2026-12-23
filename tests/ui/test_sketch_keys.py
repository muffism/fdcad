"""Enter and Escape in an open sketch, sent to the window as a real key press is."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QScrollArea
from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Line
from fdcad.ui.command_tabs.ribbon import RibbonPanel
from fdcad.ui.main_window.window import MainWindow
from tests.ui.test_sketch_mode import _click, _folders, _front_sketch, _new_part, window

__all__ = ["_folders", "window"]


@pytest.mark.parametrize(("name", "sizes"), [("corner_rectangle", ["57", "39"]), ("line", ["57"])])
def test_enter_in_the_size_box_does_not_repeat_the_last_command(
    qtbot: QtBot, window: MainWindow, name: str, sizes: list[str]
) -> None:
    _new_part(qtbot, window)
    canvas = _front_sketch(qtbot, window)
    canvas.set_tool(name)
    canvas.setFocus()
    _click(qtbot, canvas, 0, 0)
    qtbot.mouseMove(canvas, canvas.to_screen((20.0, 15.0)).toPoint())
    for size in sizes:
        canvas.values.type_key(size[0])
        box = canvas.values.box
        assert box is not None
        box.edit.setText(size)
        # The window asks the focused field first; unclaimed, Return is a shortcut there.
        ask = QKeyEvent(
            QEvent.Type.ShortcutOverride, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier
        )
        ask.ignore()
        QApplication.sendEvent(box.edit, ask)
        assert ask.isAccepted()
        qtbot.keyClick(box.edit, Qt.Key.Key_Return)
    qtbot.keyClick(canvas, Qt.Key.Key_Return)  # no box open: places the shape
    sk = canvas.edit.sketch
    assert len([e for e in sk.entities.values() if isinstance(e, Line)]) == len(sizes) ** 2
    assert [d.param.expr for d in sk.dimensions] == sizes
    assert canvas.tool is not None and canvas.tool.name == name
    assert window.status.text().endswith("click to place. Right click or Escape to stop.")
    assert window.status.text().endswith("click to place. Right click or Escape to stop.")


def test_a_click_on_the_ribbon_leaves_the_keys_where_they_are(
    qtbot: QtBot, window: MainWindow
) -> None:
    _new_part(qtbot, window)
    _front_sketch(qtbot, window)
    panels = window.command_tabs.findChildren(RibbonPanel)
    assert panels
    for panel in panels:
        assert isinstance(panel.scroll_area, QScrollArea)
        assert panel.scroll_area.focusPolicy() == Qt.FocusPolicy.NoFocus
        assert panel.scroll_area.viewport().focusPolicy() == Qt.FocusPolicy.NoFocus


@pytest.mark.parametrize("name", ["mirror", "circular_pattern"])
def test_a_panel_with_no_value_field_leaves_the_keys_to_the_view(
    qtbot: QtBot, window: MainWindow, name: str
) -> None:
    tab = _new_part(qtbot, window)
    old = QApplication.focusWidget()
    if old is not None:
        old.clearFocus()  # as after OK, when the focused field goes away
    window.insert_feature(name, "")
    assert window.editing == "feature"
    assert window.focusWidget() is tab.viewport  # its Escape cancels the feature (W6.5)
