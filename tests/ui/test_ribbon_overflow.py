"""The ends of a command tab with and without room for all its tools (D2891)."""

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from fdcad.ui.command_tabs.ribbon import RibbonPanel
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.themes import theme
from fdcad.ui.themes.theme import Theme
from tests.ui.test_main_window import _folders, window
from tests.ui.test_ui_polish_controls import styled

__all__ = ["_folders", "styled", "window"]


def _check_edges(panel: RibbonPanel) -> None:
    viewport = panel.scroll_area.viewport()
    bar = panel.scroll_area.horizontalScrollBar()
    assert panel.previous_group.isVisible() == (bar.value() > 0)
    assert panel.next_group.isVisible() == (bar.value() < bar.maximum())
    for arrow, x in [(panel.previous_group, 0), (panel.next_group, viewport.width() - 24)]:
        if arrow.isVisible():
            assert arrow.width() == 24 and arrow.height() >= 24
            assert arrow.mapTo(viewport, QPoint()).x() == x
            assert viewport.childAt(arrow.geometry().center()) is arrow
            assert arrow.accessibleName()


@pytest.mark.parametrize(("width", "height"), [(1280, 720), (1440, 900)])
def test_command_edges(window: MainWindow, qtbot: QtBot, width: int, height: int) -> None:
    window.resize(width, height)
    tabs = window.command_tabs
    assert tabs.count() == 7
    for index in range(tabs.count()):
        tabs.setCurrentIndex(index)
        panel = tabs.currentWidget()
        assert isinstance(panel, RibbonPanel)
        qtbot.wait(10)
        viewport = panel.scroll_area.viewport()
        bar = panel.scroll_area.horizontalScrollBar()
        assert bar.maximum() == max(0, panel.content.minimumSizeHint().width() - viewport.width())
        _check_edges(panel)
        # The first group starts at the card margin. Later ones start beside the arrow.
        stops = {0, bar.maximum()}
        stops.update(g.x() - 24 for g in panel.groups if 0 < g.x() - 24 < bar.maximum())
        for arrow, targets in (
            (panel.next_group, sorted(stops)[1:]),
            (panel.previous_group, sorted(stops, reverse=True)[1:]),
        ):
            for target in targets:
                qtbot.mouseClick(arrow, Qt.MouseButton.LeftButton)
                QApplication.processEvents()
                assert bar.value() == target
                _check_edges(panel)


@pytest.mark.parametrize(("width", "height"), [(1280, 720), (1440, 900)])
def test_tab_through_tools(
    styled: QApplication, window: MainWindow, qtbot: QtBot, width: int, height: int
) -> None:
    window.resize(width, height)
    window.activateWindow()
    tabs = window.command_tabs
    for index in range(tabs.count()):
        tabs.setCurrentIndex(index)
        panel = tabs.currentWidget()
        assert isinstance(panel, RibbonPanel)
        buttons = panel.buttons()
        # Exercise every command position, including tools that need a particular selection.
        for button in buttons:
            button.setEnabled(True)
        qtbot.wait(10)
        viewport = panel.scroll_area.viewport()
        bar = panel.scroll_area.horizontalScrollBar()
        maximum = bar.maximum()
        positions = [group.geometry() for group in panel.groups]
        buttons[0].setFocus()
        for key, path in [(Qt.Key.Key_Tab, buttons), (Qt.Key.Key_Backtab, buttons[::-1])]:
            for i, button in enumerate(path):
                if i:
                    qtbot.keyClick(path[i - 1], key)
                    assert button.property("keyfocus")
                    assert not path[i - 1].property("keyfocus")
                assert button.hasFocus(), button.text()
                rect = QRect(button.mapTo(viewport, QPoint()), button.size())
                assert viewport.rect().contains(rect), button.text()
                for arrow in (panel.previous_group, panel.next_group):
                    assert not arrow.isVisible() or not rect.intersects(arrow.geometry())
            styled.processEvents()
            assert bar.maximum() == maximum
            assert [group.geometry() for group in panel.groups] == positions


def test_resize_and_focus(qtbot: QtBot, window: MainWindow) -> None:
    panel = window.command_tabs.currentWidget()
    assert isinstance(panel, RibbonPanel)
    window.resize(1024, 720)
    window.activateWindow()
    qtbot.wait(10)
    bar = panel.scroll_area.horizontalScrollBar()
    assert bar.maximum() > 0
    first, last = panel.buttons()[0], panel.buttons()[-1]
    first.setEnabled(True)
    last.setEnabled(True)
    last.setFocus()
    assert bar.value() == bar.maximum()
    first.setFocus()
    assert bar.value() == 0
    # A tool can be inside the viewport but partly behind an arrow after a wheel turn.
    last.setFocus()
    bar.setValue(first.mapTo(panel.content, QPoint()).x() - 1)
    first.setFocus()
    assert bar.value() == 0
    bar.setValue(bar.maximum() // 2)
    _check_edges(panel)
    window.resize(panel.sizeHint().width() + 200, 900)
    qtbot.wait(10)
    assert bar.maximum() == 0
    _check_edges(panel)
    last.setFocus()
    window.resize(1024, 720)
    qtbot.wait(10)
    assert bar.value() == bar.maximum() > 0
    _check_edges(panel)


def test_step_controls_scale(window: MainWindow) -> None:
    from fdcad.ui import accessibility
    from fdcad.ui.command_tabs import ribbon

    panel = window.command_tabs.currentWidget()
    assert isinstance(panel, RibbonPanel)
    try:
        for large in (True, False):
            accessibility.apply_large_controls(window, large)
            for button in (panel.previous_group, panel.next_group):
                assert not button.icon().isNull()
                assert button.width() == round(24 * (accessibility.LARGE if large else 1))
                assert button.iconSize().width() == ribbon.small_icon_size(button)
    finally:
        accessibility.apply_large_controls(window, False)


def _ink(panel: RibbonPanel) -> QColor:
    """The most opaque colour of the next arrow's icon."""
    image = panel.next_group.icon().pixmap(24, 24).toImage()
    pixels = (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height()))
    return max(pixels, key=lambda c: c.alpha())


def test_step_arrows_follow_the_theme(window: MainWindow) -> None:
    """A theme change draws the arrows again in the new text colour (D2891)."""
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    panel = window.command_tabs.panels()[0]
    try:
        theme.apply_theme(app, Theme.LIGHT)
        window.command_tabs.theme_changed()
        light = _ink(panel).name()
        theme.apply_theme(app, Theme.DARK)
        window.command_tabs.theme_changed()
        dark = _ink(panel).name()
        assert light != dark
    finally:
        theme.apply_theme(app, Theme.LIGHT)
        window.command_tabs.theme_changed()
