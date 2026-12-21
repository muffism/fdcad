"""Hole tabs, pattern picks and first use hints at the default panel width (D2892)."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import QAbstractItemView
from pytestqt.qtbot import QtBot

from fdcad.ui.body_tools import flow
from fdcad.ui.help import hints
from fdcad.ui.main_window.window import MainWindow
from tests.ui.test_body_tools import _hole_wall, _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def test_hole_tabs_stay_above_the_active_card(qtbot: QtBot, window: MainWindow) -> None:
    tab, ids = _open(qtbot, window)
    hints.turn_off(window.settings.store)
    window.commands.trigger("feature.hole")
    panel = window.panel
    form = panel.form
    bar = form.tabs
    assert panel.hint.isHidden()
    assert "tabs" not in panel.groups and panel.tab_bar_box.isAncestorOf(bar)
    scroll = panel.groups_scroll.verticalScrollBar()
    qtbot.waitUntil(lambda: scroll.maximum() > 0)
    bar.setFocus()
    scroll.setValue(scroll.maximum())
    qtbot.keyClick(bar, Qt.Key.Key_Right)
    assert bar.hasFocus() and bar.currentIndex() == 1 and scroll.value() == 0
    assert panel.groups["positions"].isVisible() and panel.groups["type"].isHidden()
    assert panel.current_feature() is None
    body = tab.session.report.body
    top = body.face(f"{ids['plate']}/cap/end")
    assert form.take_point(body, [top], (10.0, 10.0, 10.0))
    qtbot.keyClick(bar, Qt.Key.Key_Left)
    assert panel.groups["type"].isVisible() and panel.groups["positions"].isHidden()
    assert panel.current_feature().data["positions"]
    assert window.left.width() <= window.default_left_width()
    panel.reject()
    assert flow.start(window, "feature.circular_pattern")
    assert panel.tab_bar_box.isHidden() and panel.tab_bar_layout.count() == 0
    panel.reject()


def test_pattern_picks_grow_on_pick_and_edit(qtbot: QtBot, window: MainWindow) -> None:
    tab, ids = _open(qtbot, window)
    assert flow.start(window, "feature.circular_pattern")
    panel = window.panel
    form = panel.body_form
    faces, bodies = form.widgets["faces"], form.widgets["bodies"]
    empty = form.widgets["axis"].list.height()
    assert faces.list.height() == bodies.list.height() == empty
    assert empty >= faces.list.fontMetrics().height()
    assert faces.list.selectionMode() == QAbstractItemView.SelectionMode.ExtendedSelection
    wall = _hole_wall(tab)
    top = tab.session.report.body.face(f"{ids['plate']}/cap/end")
    faces.list.setFocus()
    qtbot.waitUntil(lambda: form.active_pick == "faces")
    assert form.take_pick([wall]) is None
    assert faces.list.height() > empty and bodies.list.height() == empty
    assert form.take_pick([top]) is None
    saved = panel.current_feature()
    assert len(saved.refs["faces"]) == 2
    faces.clear_all()
    assert faces.list.height() == empty
    qtbot.keyClick(faces.list, Qt.Key.Key_Tab)
    assert bodies.list.hasFocus() and form.active_pick == "bodies"
    assert form.take_pick([wall]) is None
    assert bodies.list.height() > empty and len(bodies.refs()) == 1
    assert form.take_pick([top]) is None
    assert not bodies.refs() and bodies.list.height() == empty
    panel.reject()
    panel.begin(tab.session, saved, is_new=False)
    restored = panel.body_form.widgets["faces"]
    assert restored.refs() == saved.refs["faces"] and restored.list.height() > empty
    restored.list.setFocus()
    qtbot.waitUntil(restored.list.hasFocus)
    restored.list.selectAll()
    assert len(restored.list.selectedItems()) == 2
    qtbot.keyClick(restored.list, Qt.Key.Key_Delete)
    assert not restored.refs()
    assert restored.list.height() == empty and "faces" not in panel.current_feature().refs
    panel.reject()


def test_hint_links_wrap_as_whole_phrases(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    hints.reset(window.settings.store)
    assert flow.start(window, "feature.circular_pattern")
    panel = window.panel
    doc = QTextDocument()
    doc.setHtml(panel.hint.text())
    # Qt converts spaces in non-wrapping spans to non-breaking spaces.
    assert "Show\xa0Me" in doc.toRawText()
    assert "Turn\xa0off\xa0hints" in doc.toRawText()
    window.help.help_for_tool = lambda: None  # type: ignore[method-assign]
    with qtbot.waitSignal(panel.help_requested):
        panel.hint.linkActivated.emit("show")
    panel.hint.linkActivated.emit("off")
    assert panel.hint.isHidden() and not hints.should_show(window.settings.store, "hole")
    panel.reject()
