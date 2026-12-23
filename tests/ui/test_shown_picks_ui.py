"""Pick lists can be read and their picks are marked in the view (user test finding 11,
D2943)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QListWidget
from pytestqt.qtbot import QtBot

from fdcad.core.naming.select import reference_for
from fdcad.ui.body_tools.form_widget import PickBox
from fdcad.ui.main_window.shown_picks import shape_of
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.property_panel.forms.base import PickList, ref_label
from fdcad.ui.viewport.pick_marks import PickMarks
from tests.core.naming.test_weak_names import all_edges, midpoint
from tests.ui.test_body_tools import _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def _texts(rows: QListWidget) -> list[str]:
    return [rows.item(i).text() for i in range(rows.count())]


def _marks(window: MainWindow) -> PickMarks:
    """Give the tab's stand in for the 3D view (there is none offscreen) real marks."""
    assert window.current is not None
    view: Any = window.current.viewport
    if not hasattr(view, "pick_marks"):
        view.pick_marks = PickMarks(SimpleNamespace(_view=None, _context=None))  # type: ignore[arg-type]
        view.selected = list
        view.released = False
    return view.pick_marks  # type: ignore[no-any-return]


def _edges(window: MainWindow, count: int) -> list[dict[str, Any]]:
    """References of ``count`` edges with the same label."""
    assert window.current is not None and window.current.session.report is not None
    body = window.current.session.report.body
    assert body is not None
    doc = window.current.session.document
    alike: dict[str, list[dict[str, Any]]] = {}
    for edge in all_edges(body.shape):
        ref = reference_for(body, edge)
        assert ref is not None
        alike.setdefault(ref_label(doc, ref), []).append(ref)
    return next(refs for refs in alike.values() if len(refs) >= count)[:count]


def _hover(rows: QListWidget, row: int) -> None:
    """Move the cursor over a row; -1 moves it off the list, which is no taller than its
    rows (D2912)."""
    if row < 0:
        QApplication.sendEvent(rows.viewport(), QEvent(QEvent.Type.Leave))
        return
    at = QPointF(rows.visualItemRect(rows.item(row)).center())
    none = Qt.MouseButton.NoButton
    move = QMouseEvent(QEvent.Type.MouseMove, at, at, none, none, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(rows.viewport(), move)


def test_rows_differ_and_the_view_marks_them(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    window.commands.actions["feature.fillet"].trigger()
    assert window.panel is not None and window.current is not None
    form: Any = window.panel.form
    picks: PickList = form.items
    refs = _edges(window, 3)
    for ref in refs:
        assert picks.add(ref)
    texts = _texts(picks.list)
    assert len(set(texts)) == 3 and texts[0].endswith(" (1)") and texts[2].endswith(" (3)")
    assert "mm long" in picks.list.item(0).toolTip() and "/" not in picks.list.item(0).toolTip()
    marks = _marks(window)
    qtbot.waitUntil(lambda: len(marks.listed) == 3)
    assert marks.pointed == []

    _hover(picks.list, 1)
    qtbot.waitUntil(lambda: len(marks.pointed) == 1)
    body = window.current.session.report.body
    assert marks.pointed[0].IsSame(shape_of(body, refs[1]))
    _hover(picks.list, -1)
    qtbot.waitUntil(lambda: marks.pointed == [])

    picks.list.item(0).setSelected(True)
    qtbot.waitUntil(lambda: len(marks.pointed) == 1)
    assert marks.pointed[0].IsSame(shape_of(body, refs[0]))
    picks.remove_selected()
    qtbot.waitUntil(lambda: len(marks.listed) == 2)
    assert not any(s.IsSame(shape_of(body, refs[0])) for s in marks.listed)
    assert [t[-3:] for t in _texts(picks.list)] == ["(1)", "(2)"]
    picks.list.clearSelection()
    picks.list.item(0).setSelected(True)
    picks.remove_selected()
    assert not _texts(picks.list)[0].endswith(")")  # one row needs no number

    window.panel.reject()
    assert marks.listed == [] and marks.pointed == []


def test_a_list_of_another_type_is_not_marked(qtbot: QtBot, window: MainWindow) -> None:
    """The edges stay in their list when the type changes to Face; the view shows only
    what the type uses."""
    _open(qtbot, window)
    window.commands.actions["feature.fillet"].trigger()
    assert window.panel is not None and window.current is not None
    form: Any = window.panel.form
    form.items.add(_edges(window, 1)[0])
    marks = _marks(window)
    qtbot.waitUntil(lambda: len(marks.listed) == 1)
    form.kind.setCurrentIndex(form.kind.findData("face"))
    qtbot.waitUntil(lambda: marks.listed == [])
    window.panel.reject()


def test_the_other_pick_box_numbers_and_marks_too(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    window.commands.actions["feature.move_face"].trigger()
    assert window.panel is not None and window.current is not None
    box = next(b for b in window.panel.findChildren(PickBox) if "face" in b.spec.accept)
    report = window.current.session.report
    assert report is not None and report.body is not None
    for _name, face in report.body.faces[:2]:
        ref = reference_for(report.body, face)
        assert ref is not None
        box.add(ref, "Face of Extrude 1")
    window.shown_picks.refresh()
    assert _texts(box.list) == ["Face of Extrude 1 (1)", "Face of Extrude 1 (2)"]
    marks = _marks(window)
    qtbot.waitUntil(lambda: len(marks.listed) == 2)
    box.list.item(1).setSelected(True)
    qtbot.waitUntil(lambda: len(marks.pointed) == 1)
    window.panel.reject()


def test_edges_that_share_a_name_are_told_apart_by_place(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    assert window.current is not None and window.current.session.report is not None
    body = window.current.session.report.body
    assert body is not None

    class Shared:
        """A body whose edges all answer to one name."""

        shape = body.shape

        def edges(self, _name: str) -> list[Any]:
            return list(all_edges(body.shape))

    for edge in all_edges(body.shape)[:4]:
        ref = reference_for(body, edge)
        found = shape_of(Shared(), ref)  # type: ignore[arg-type]
        assert midpoint(found, body) == pytest.approx(midpoint(edge, body))


def test_the_plane_list_does_not_say_none_above_a_picked_face(
    qtbot: QtBot, window: MainWindow
) -> None:
    _open(qtbot, window)
    window.commands.actions["feature.mirror"].trigger()
    assert window.panel is not None and window.current is not None
    box = next(b for b in window.panel.findChildren(PickBox) if b.combo is not None)
    assert box.combo is not None and box.combo.currentText() == "(none)"
    report = window.current.session.report
    assert report is not None and report.body is not None
    ref = reference_for(report.body, report.body.faces[0][1])
    assert ref is not None
    box.add(ref, "Face of Extrude 1")
    assert box.combo.currentText() == "(picked in the view)" and len(box.refs()) == 1
    box.combo.setCurrentIndex(1)
    box.combo.activated.emit(1)
    assert box.combo.currentIndex() == 1 and box.refs() == [box.combo.itemData(1)]
    assert box.combo.itemText(0) == "(none)"
    box.clear_all()
    assert box.combo.currentText() == "(none)"
    window.panel.reject()
