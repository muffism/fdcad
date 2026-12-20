"""Errors tab order, selection, filters and space at the default dock width (D2885)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QStyle
from pytestqt.qtbot import QtBot

from fdcad.core.features.base import FeatureState, Fix, Issue
from fdcad.ui.errors import panel
from fdcad.ui.errors.panel import Entry, ErrorsPanel
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.session import DocumentSession
from tests.ui.test_errors_panel import _folders, window
from tests.ui.test_ui_polish_controls import styled

__all__ = ["_folders", "styled", "window"]


@pytest.fixture
def rows(monkeypatch: pytest.MonkeyPatch) -> list[Entry]:
    result = [
        Entry("a", "Z fillet", Issue(FeatureState.ERROR, "Radius too large.", code="radius")),
        Entry("b", "A shell", Issue(FeatureState.ERROR, "Missing face.", code="face")),
        Entry("b", "A shell", Issue(FeatureState.WARNING, "Thin wall.", [Fix("Edit", "edit")])),
    ]
    monkeypatch.setattr(panel, "entries", lambda _: result)
    return result


def test_first_cause_without_moving_focus(
    qtbot: QtBot, window: MainWindow, rows: list[Entry]
) -> None:
    left, errors = window.left, window.errors
    assert left is not None and errors is not None
    page = left.currentWidget()
    editor = QLineEdit()
    qtbot.addWidget(editor)
    editor.show()
    editor.activateWindow()
    editor.setFocus()
    qtbot.waitUntil(editor.hasFocus)
    rows[0].issue.highlight = ["edge1"]
    highlights: list[list[str]] = []
    errors.highlight_requested.connect(highlights.append)
    errors.set_session(DocumentSession())
    assert editor.hasFocus() and left.currentWidget() is page
    assert [errors._entry_at(i) for i in range(3)] == rows
    assert errors.table.currentRow() == 0
    assert "Radius too large." in errors.detail.toPlainText()
    assert not highlights
    left.setCurrentWidget(errors)
    assert highlights == [["edge1"]]


def test_rebuild_tracks_issue_and_replaces_fixes(qtbot: QtBot, rows: list[Entry]) -> None:
    p = ErrorsPanel()
    qtbot.addWidget(p)
    session = DocumentSession()
    p.set_session(session)
    p.show()
    p.select(2)
    old = p.fix_buttons[0]
    rows.insert(0, Entry("a", "Z fillet", Issue(FeatureState.WARNING, "Thin wall.")))
    fix = Fix("New fix", "new")
    rows[-1] = Entry("b", "Renamed", Issue(FeatureState.WARNING, "Thin wall.", [fix]))
    session.rebuilt.emit(None)
    assert p._entry_at(p.table.currentRow()) == rows[-1]
    assert "Renamed" in p.detail.toPlainText()
    assert old.isHidden() and not old.isEnabled()
    with qtbot.waitSignal(p.fix_requested) as sent:
        p.fix_buttons[0].click()
    assert sent.args == ["b", fix]
    rows.pop()
    session.rebuilt.emit(None)
    assert p.table.currentRow() == 0 and not p.fix_buttons


def test_clicked_sort_and_keyboard_route_to_current_issue(qtbot: QtBot, rows: list[Entry]) -> None:
    p = ErrorsPanel()
    qtbot.addWidget(p)
    p.set_session(DocumentSession())
    p.show()
    p.select(0)
    header = p.table.horizontalHeader()
    pos = QPoint(header.sectionViewportPosition(1) + 10, header.height() // 2)
    qtbot.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert p.table.currentRow() == 2
    qtbot.keyClick(p.table, Qt.Key.Key_Up)
    assert "Thin wall." in p.detail.toPlainText()
    with qtbot.waitSignal(p.fix_requested) as sent:
        p.fix_buttons[0].click()
    assert sent.args == ["b", rows[2].issue.fixes[0]]
    p.select(1)
    rows[1] = Entry("b", "A shell", Issue(FeatureState.ERROR, "New face missing.", code="face"))
    p.refresh()
    assert p.table.item(0, 1).text() == "A shell"
    assert "New face missing." in p.detail.toPlainText()
    with qtbot.waitSignal(p.feature_requested) as opened:
        p.open_button.click()
    assert opened.args == ["b"]


def test_filters_distinguish_hidden_issues_from_no_issues(qtbot: QtBot, rows: list[Entry]) -> None:
    p = ErrorsPanel()
    qtbot.addWidget(p)
    p.set_session(DocumentSession())
    p.show()
    p.show_errors.setChecked(False)
    assert "Thin wall." in p.detail.toPlainText()
    with qtbot.waitSignal(p.count_changed) as sent:
        p.show_warnings.setChecked(False)
    assert sent.args == [3]
    assert p.empty.isVisible() and "No problems match these filters" in p.empty.text()
    assert not p.detail.toPlainText() and not p.fix_buttons and p.open_button.isHidden()
    rows.clear()
    p.refresh()
    assert p.empty.text() == "No warnings or errors."


def test_headers_and_two_digit_count_fit(
    qtbot: QtBot, styled: QApplication, window: MainWindow, rows: list[Entry]
) -> None:
    left, p = window.left, window.errors
    assert left is not None and p is not None
    rows.extend([rows[-1]] * 18)
    rows[0] = Entry("a", "Fillet <top> " + "x" * 90, rows[0].issue)
    p.set_session(DocumentSession())
    left.setCurrentWidget(p)
    qtbot.wait(30)
    bar = left.tabBar()
    assert bar.tabText(left.indexOf(p)) == "21"
    assert bar.tabRect(bar.count() - 1).right() < left.width()
    assert p.width() <= window.default_left_width()
    header = p.table.horizontalHeader()
    info = header.fontInfo()
    print(
        f"Header requested={header.font().toString()} resolved={info.family()!r} "
        f"pt={info.pointSizeF()} px={info.pixelSize()} dpi={header.logicalDpiX()} "
        f"has_F={header.fontMetrics().inFontUcs4(ord('F'))} "
        f"Feature={header.fontMetrics().horizontalAdvance('Feature')} "
        f"columns={[header.sectionSize(i) for i in range(3)]}"
    )
    assert p.table.horizontalScrollBar().maximum() == 0
    assert header.sectionSize(2) > max(header.sectionSize(0), header.sectionSize(1))
    assert header.length() <= p.table.viewport().width()
    mark = header.style().pixelMetric(QStyle.PixelMetric.PM_HeaderMarkSize, None, header)
    for i in range(3):
        label = p.table.horizontalHeaderItem(i).text()
        assert header.sectionSize(i) >= header.fontMetrics().horizontalAdvance(label) + mark + 4
    assert p.detail.height() >= 4 * p.detail.fontMetrics().height()
    assert p.table.item(0, 1).toolTip() == rows[0].feature
    assert rows[0].feature in p.detail.toPlainText()
    p.table.sortItems(1, Qt.SortOrder.AscendingOrder)
    p.select(1)
    qtbot.wait(20)
    p.select(0)
    qtbot.wait(20)
    rect = p.table.visualItemRect(p.table.currentItem())
    assert p.table.viewport().rect().contains(rect)


def test_long_explanation_leaves_actions_reachable(qtbot: QtBot, rows: list[Entry]) -> None:
    p = ErrorsPanel()
    qtbot.addWidget(p)
    p.resize(260, 450)
    rows[0].issue.message = "Check this face. " * 100
    p.set_session(DocumentSession())
    p.show()
    qtbot.wait(20)
    assert p.detail.verticalScrollBar().maximum() > 0
    assert p.table.viewport().height() >= p.table.rowHeight(0)
    assert p.height() == 450 and p.rect().contains(p.open_button.geometry())
