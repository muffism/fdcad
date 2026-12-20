"""Opening a feature keeps the field that receives typing in view (D2880)."""

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from fdcad.samples.make import SAMPLE_DIR
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.property_panel.groups import Group
from fdcad.ui.property_panel.panel import PropertyPanel, ValueField
from tests.ui.sweep_support import close_part, open_part, pump
from tests.ui.test_panel_widths import _folders, window  # noqa: F401


def _layout() -> None:
    for _ in range(12):
        pump()


def _edit(win: MainWindow, kind: str) -> PropertyPanel:
    assert win.current and win.panel
    feature = next(f for f in win.current.session.document.features if f.type == kind)
    win.edit_feature(feature.id)
    _layout()
    return win.panel


def _visible(panel: PropertyPanel, widget: QWidget) -> None:
    viewport = panel.groups_scroll.viewport()
    rect = QRect(widget.mapTo(viewport, QPoint()), widget.size())
    assert widget.isVisible() and viewport.rect().contains(rect), (rect, viewport.rect())


def _focused(panel: PropertyPanel, name: str) -> ValueField:
    field = panel.form.fields[name] if panel.form else panel.values[name]
    assert field.edit.hasFocus()
    _visible(panel, field)
    return field


@pytest.mark.parametrize("height", [720, 900])
def test_shell_after_other_edits(window: MainWindow, height: int) -> None:  # noqa: F811
    window.resize(1280, height)
    tab = open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    for kind in ("extrude", "fillet"):
        panel = _edit(window, kind)
        panel.cancel()
        _layout()
    close_part(window, tab)
    tab = open_part(window, SAMPLE_DIR / "tapped_housing.fdprt")
    _edit(window, "hole").cancel()
    close_part(window, tab)
    open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    panel = _edit(window, "shell")
    thickness = _focused(panel, "thickness")
    QTest.keyClicks(thickness.edit, "3")
    _layout()
    assert _focused(panel, "thickness").edit.text() == "3"
    bar = panel.groups_scroll.verticalScrollBar()
    bar.setValue(bar.maximum())
    _layout()
    assert bar.value() == bar.maximum() > 0
    panel.cancel()
    assert _focused(_edit(window, "shell"), "thickness").edit.text() == "2"


@pytest.mark.parametrize("height", [720, 900])
def test_fresh_edit_and_tab(window: MainWindow, height: int) -> None:  # noqa: F811
    window.resize(1280, height)
    open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    panel = _edit(window, "extrude")
    _focused(panel, "depth")
    for _ in range(12):
        target = window.focusWidget()
        assert target
        QTest.keyClick(target, Qt.Key.Key_Tab)
        _layout()
        if panel.values["end_twist"].edit.hasFocus():
            break
    _focused(panel, "end_twist")
    panel.cancel()
    _focused(_edit(window, "fillet"), "radius")


def test_switch_parts_before_layout(window: MainWindow) -> None:  # noqa: F811
    window.resize(1280, 720)
    loft = open_part(window, SAMPLE_DIR / "lofted_handle.fdprt")
    box = open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    window.edit_feature(next(f.id for f in box.session.document.features if f.type == "fillet"))
    window.tabs.setCurrentWidget(loft)
    assert window.panel and not window.panel.is_editing
    panel = _edit(window, "loft")
    assert panel.form and not panel.form.fields["start_length"].isVisible()
    assert panel.groups_scroll.verticalScrollBar().value() == 0
    _visible(panel, panel.groups["profiles"].arrow)


def test_pattern_after_scrolling(window: MainWindow) -> None:  # noqa: F811
    window.resize(1280, 720)
    open_part(window, SAMPLE_DIR / "patterned_flange.fdprt")
    panel = _edit(window, "circular_pattern")
    bar = panel.groups_scroll.verticalScrollBar()
    bar.setValue(bar.maximum())
    panel.cancel()
    _edit(window, "circular_pattern")
    assert bar.value() == 0
    _visible(panel, panel.values["angle1"])


def test_folded_parameters_stay_folded(
    window: MainWindow,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Group, "folded", set())
    open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    panel = _edit(window, "shell")
    panel.groups["parameters"].arrow.click()
    panel.cancel()
    _edit(window, "shell")
    group = panel.groups["parameters"]
    assert not group.is_expanded()
    _visible(panel, group.arrow)


def test_tab_reveals_the_value_below_the_editor(window: MainWindow) -> None:  # noqa: F811
    window.resize(1280, 720)
    open_part(window, SAMPLE_DIR / "enclosure.fdprt")
    panel = _edit(window, "extrude")
    field = panel.values["profile_offset"]
    previous = panel.values["end_scale"].edit
    previous.setFocus()
    # Put the bottom of the text box at the bottom of the viewport.
    scroll = panel.groups_scroll
    bottom = field.edit.mapTo(panel.groups_box, QPoint(0, field.edit.height())).y()
    scroll.verticalScrollBar().setValue(bottom - scroll.viewport().height())
    _visible(panel, field.edit)
    QTest.keyClick(previous, Qt.Key.Key_Tab)
    _layout()
    _focused(panel, "profile_offset")
