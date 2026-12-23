"""The floating tool windows open beside the part and close with one key (D2973)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from pytestqt.qtbot import QtBot

from fdcad.ui.main_window.tool_windows import TOOLS, corner
from fdcad.ui.main_window.window import MainWindow
from tests.ui.test_body_display import _open
from tests.ui.test_revolve_edge_axis import _folders, window  # noqa: F401  (fixtures)


def test_the_corner_keeps_a_window_in_the_view_and_clear_of_the_others() -> None:
    view, screen = QRect(300, 200, 1000, 700), QRect(0, 0, 1600, 1000)
    size = QRect(0, 0, 340, 520)
    first = corner(view, size, [], screen)
    assert first == QPoint(1299 - 340 - 12, 212)
    second = corner(view, size, [first], screen)
    assert second.x() < first.x() and second.y() > first.y()
    small = QRect(0, 0, 500, 400)
    assert corner(view, size, [], small) == QPoint(499 - 340, 0)  # never off the screen


@pytest.mark.parametrize("name", ["mass_properties", "zebra", "draft_analysis"])
def test_a_closed_tool_window_opens_with_the_next_click(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
    name: str,
) -> None:
    """Its button stayed down, so the next click did nothing the user could see."""
    _open(qtbot, window)
    command, tool = TOOLS[name], getattr(window, name)
    action = window.commands.actions[command]
    action.trigger()
    assert tool.panel.isVisible() and action.isChecked()
    qtbot.keyClick(tool.panel, Qt.Key.Key_Escape)
    assert not tool.panel.isVisible() and not action.isChecked()
    action.trigger()
    assert tool.panel.isVisible()
    tool.panel.close()  # the close button of the window
    assert not tool.panel.isVisible() and not action.isChecked()


def test_escape_closes_measure(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    _open(qtbot, window)
    window.commands.trigger("evaluate.measure")
    box = window.measure_tool.box
    assert box is not None and box.isVisible()
    qtbot.keyClick(box, Qt.Key.Key_Escape)
    assert window.measure_tool.box is None


def test_a_tool_window_opens_in_the_corner_and_stays_where_it_is_moved(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    tab = _open(qtbot, window)
    action = window.commands.actions["evaluate.mass_properties"]
    panel = window.mass_properties.panel
    action.trigger()
    top_right = tab.viewport.mapToGlobal(QPoint(tab.viewport.width(), 0))
    assert abs(panel.x() + panel.width() - top_right.x()) < 30
    assert 0 <= panel.y() - top_right.y() < 60
    panel.move(40, 50)
    action.trigger()
    action.trigger()
    assert panel.pos() == QPoint(40, 50)
