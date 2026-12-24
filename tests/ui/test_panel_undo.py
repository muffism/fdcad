"""Undo and Redo while a feature panel is open (D3040)."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Param
from fdcad.core.features.modify import edges_of
from fdcad.ui import strings
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.preferences.settings import Settings
from fdcad.ui.property_panel.forms.base import REMEMBERED
from fdcad.ui.property_panel.panel import PropertyPanel
from fdcad.ui.session import DocumentSession
from tests.core.features.test_features import plate


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[MainWindow]:
    monkeypatch.setenv("FDCAD_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("FDCAD_DATA_DIR", str(tmp_path / "data"))
    REMEMBERED.clear()
    win = MainWindow(Settings(QSettings(str(tmp_path / "p.ini"), QSettings.Format.IniFormat)))
    win.show()
    win.finish_setup()
    session = DocumentSession(plate()[0], None, win)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        win.add_session(session)
    win.activateWindow()
    qtbot.waitUntil(lambda: QApplication.activeWindow() is win, timeout=5000)
    yield win
    while win.tabs.count():
        tab = win.tabs.widget(0)
        assert isinstance(tab, DocumentTab)
        tab.session.cancel_rebuild()
        tab.session.wait()
        tab.autosaver.discard()
        win.tabs.removeTab(0)
    win.close()
    win.deleteLater()


def _settle(panel: PropertyPanel, steps: int | None = None) -> None:
    """Let the panel note its changes and show its new rows."""
    for _ in range(5):
        QApplication.processEvents()
    if steps is not None:
        assert panel.history.stack.index() == steps


def _press(key: Qt.Key) -> None:
    """Press Ctrl and ``key`` as the keyboard does: the window's shortcuts come first."""
    focused = QApplication.focusWidget()
    assert focused is not None
    QTest.keyClick(focused, key, Qt.KeyboardModifier.ControlModifier)
    for _ in range(5):
        QApplication.processEvents()


def _type(panel: PropertyPanel, field: Any, text: str) -> None:
    field.edit.setFocus()
    field.edit.selectAll()
    QTest.keyClicks(field.edit, text)
    _settle(panel)


def _fillet(window: MainWindow) -> tuple[PropertyPanel, Any, list[Any]]:
    """A new Fillet panel, the body and four edges to pick."""
    window.commands.actions["feature.fillet"].trigger()
    panel = window.panel
    assert panel is not None and panel.feature is not None and window.current is not None
    report = window.current.session.report
    assert report is not None and report.body is not None
    face = next(f for n, f in report.body.faces if n.endswith("/cap/end"))
    _settle(panel, 0)
    return panel, report.body, edges_of(face)


def test_undo_takes_back_one_change_of_the_open_panel(window: MainWindow) -> None:
    panel, body, edges = _fillet(window)
    session = window.current.session  # type: ignore[union-attr]
    before = session.undo.index()
    for i in (0, 1):
        panel.form.take_shapes(body, [edges[i]])
        _settle(panel, i + 1)
    _type(panel, panel.form.fields["radius"], "4.5")
    _settle(panel, 3)  # the digits of one number are one step
    _press(Qt.Key.Key_Z)
    assert panel.form.fields["radius"].edit.text() == "2"
    assert len(panel.form.items.refs()) == 2
    _press(Qt.Key.Key_Z)
    assert len(panel.form.items.refs()) == 1
    _press(Qt.Key.Key_Y)
    _press(Qt.Key.Key_Y)
    assert len(panel.form.items.refs()) == 2
    assert panel.form.fields["radius"].edit.text() == "4.5"
    assert panel.is_editing and session.undo.index() == before  # the part did not change


def test_undo_with_no_change_left_says_what_to_do(window: MainWindow) -> None:
    panel, _body, _edges = _fillet(window)
    panel.form.fields["radius"].edit.setFocus()
    _press(Qt.Key.Key_Z)
    assert window.status.text() == strings.PANEL_NO_UNDO
    assert panel.is_editing
    _press(Qt.Key.Key_Y)
    assert window.status.text() == strings.PANEL_NO_REDO


def test_a_redo_that_works_takes_the_nothing_left_message_away(window: MainWindow) -> None:
    panel, body, edges = _fillet(window)
    panel.form.take_shapes(body, [edges[0]])
    _settle(panel, 1)
    _type(panel, panel.form.fields["radius"], "4.5")
    _settle(panel, 2)
    _press(Qt.Key.Key_Z)
    _press(Qt.Key.Key_Z)
    _press(Qt.Key.Key_Z)
    assert window.status.text() == strings.PANEL_NO_UNDO
    _press(Qt.Key.Key_Y)
    assert len(panel.form.items.refs()) == 1
    assert window.status.text() != strings.PANEL_NO_UNDO


def test_the_part_has_its_undo_back_when_the_panel_closes(window: MainWindow) -> None:
    panel, body, edges = _fillet(window)
    session = window.current.session  # type: ignore[union-attr]
    panel.form.take_shapes(body, [edges[0]])
    _settle(panel, 1)
    assert window.undo_group.activeStack() is panel.history.stack
    panel.reject()
    assert window.undo_group.activeStack() is session.undo
    assert panel.history.stack.count() == 0


def test_an_unfinished_number_is_undone_and_leaves_nothing_to_redo(window: MainWindow) -> None:
    session = window.current.session  # type: ignore[union-attr]
    extrude = next(f for f in session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    panel = window.panel
    assert panel is not None
    _settle(panel, 0)
    old, before = panel.values["depth"].edit.text(), panel.current_feature()
    _type(panel, panel.values["depth"], "12 abc")
    assert panel.current_feature() is None
    _settle(panel, 1)
    _press(Qt.Key.Key_Z)
    assert panel.values["depth"].edit.text() == old
    assert panel.current_feature() == before
    assert panel.history.stack.count() == 0


def test_a_choice_a_tick_and_a_number_are_steps_of_their_own(window: MainWindow) -> None:
    session = window.current.session  # type: ignore[union-attr]
    extrude = next(f for f in session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    panel = window.panel
    assert panel is not None
    _settle(panel, 0)
    box = panel.choices["end_condition"]
    box.setCurrentIndex(box.findData("mid_plane"))
    _settle(panel, 1)
    panel.flags["reverse"].setChecked(True)
    _settle(panel, 2)
    _type(panel, panel.values["depth"], "33")
    _settle(panel, 3)
    panel.history.stack.setIndex(1)
    _settle(panel, 1)
    assert not panel.flags["reverse"].isChecked()
    assert panel.choices["end_condition"].currentData() == "mid_plane"
    panel.accept()
    made = session.document.feature(extrude.id)
    assert made.params["end_condition"] == "mid_plane"
    assert made.params["depth"] == extrude.params["depth"]


def test_a_drag_of_a_handle_is_one_step(window: MainWindow) -> None:
    session = window.current.session  # type: ignore[union-attr]
    extrude = next(f for f in session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    panel = window.panel
    assert panel is not None
    old = panel.values["depth"].edit.text()
    _settle(panel, 0)
    for value in (11.0, 12.0, 13.0):
        panel.set_value("depth", value)
        _settle(panel, 1)
    window.preview.let_go("depth")
    panel.set_value("depth", 20.0)
    _settle(panel, 2)
    panel.history.stack.undo()
    assert panel.values["depth"].param() == Param("13", 13.0)
    _settle(panel, 1)
    panel.history.stack.undo()
    assert panel.values["depth"].edit.text() == old


def test_a_text_box_outside_the_panel_keeps_its_own_undo(window: MainWindow) -> None:
    panel, body, edges = _fillet(window)
    panel.form.take_shapes(body, [edges[0]])
    _settle(panel, 1)
    box = window.findChild(QLineEdit, "tree_filter") or QLineEdit(window)
    box.show()
    box.setFocus()
    QTest.keyClicks(box, "abc")
    _press(Qt.Key.Key_Z)
    assert box.text() == ""
    assert len(panel.form.items.refs()) == 1


def test_noting_a_step_leaves_the_message_line_alone(window: MainWindow) -> None:
    """A preview may say what to pick before the step is noted, one turn later (D2962)."""
    window.insert_feature("corner_relief", "")
    panel = window.panel
    assert panel is not None and panel.is_editing
    panel.message.setText("Pick edges in the view.")
    panel.history.note()
    assert panel.message.text() == "Pick edges in the view."


@pytest.mark.parametrize("close", ["escape", "enter", "cancel"])
def test_the_keyboard_goes_to_the_view_when_the_panel_closes(
    window: MainWindow, close: str
) -> None:
    """D3047: it went to the row of tabs, where Enter, Escape and Delete did nothing."""
    tab, panel = window.current, window.panel
    assert tab is not None and panel is not None
    extrude = next(f for f in tab.session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    _settle(panel)
    field = panel._active_field()
    assert field is not None
    field.edit.setFocus()
    assert QApplication.focusWidget() is field.edit
    if close == "cancel":
        window.confirm_cancel()
    else:
        QTest.keyClick(field.edit, Qt.Key.Key_Escape if close == "escape" else Qt.Key.Key_Return)
    QTest.qWait(1)
    assert window.editing == ""
    assert QApplication.focusWidget() is tab.viewport


def test_the_keyboard_stays_where_the_user_put_it(window: MainWindow) -> None:
    """A panel that closes does not take the keyboard from the tree (D3047)."""
    tab, panel = window.current, window.panel
    assert tab is not None and panel is not None and window.left is not None
    extrude = next(f for f in tab.session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    _settle(panel)
    window.left.setCurrentIndex(0)
    window.tree.setFocus()
    window.confirm_cancel()
    assert QApplication.focusWidget() is window.tree


def test_escape_closes_a_plane_panel_opened_from_the_tree(window: MainWindow) -> None:
    """The tree went away with the keyboard in it, so Escape reached nothing (D3047)."""
    tab = window.current
    assert tab is not None and window.left is not None
    window.left.setCurrentIndex(0)
    window.tree.setFocus()
    window.commands.actions["feature.ref_plane"].trigger()
    assert window.reference_tool.is_open
    assert QApplication.focusWidget() is tab.viewport


def test_ok_with_nothing_changed_adds_no_undo_step(window: MainWindow) -> None:
    """D3048: the part was marked as changed, and the next Ctrl+Z seemed to do nothing."""
    tab, panel = window.current, window.panel
    assert tab is not None and panel is not None
    session = tab.session
    extrude = next(f for f in session.document.features if f.type == "extrude")
    window.edit_feature(extrude.id)
    panel.accept()  # this part was not made in the app: the panel adds its own choices once
    session.wait()
    window.edit_feature(extrude.id)
    session.undo.setClean()
    before = session.undo.count(), session.is_dirty
    _settle(panel)
    panel.accept()
    assert window.editing == "" and (session.undo.count(), session.is_dirty) == before
    window.edit_feature(extrude.id)
    field = panel._active_field()
    assert field is not None
    _type(panel, field, "7")
    panel.accept()
    assert session.undo.count() == before[0] + 1
    assert session.document.feature(extrude.id).params["depth"].expr == "7"
