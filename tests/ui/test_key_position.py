"""Shortcuts with an input method or a non Latin layout (TR354, D2020)."""

from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QInputMethodEvent, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from pytestqt.qtbot import QtBot

from fdcad.ui.input.key_position import KeyPositionFilter, composed_letter, latin_letter


def test_letter_on_the_same_key() -> None:
    assert latin_letter("ы", 0x53, 0, "win32") == "S"  # Cyrillic layout, the S key
    assert latin_letter("\u03c3", 0x01, 0, "darwin") == "S"  # Greek sigma
    assert latin_letter("ы", 0, 39, "linux") == "S"
    assert latin_letter("s", 0x53, 0, "win32") == ""  # Latin already: Qt handles it
    assert latin_letter("1", 0x31, 0, "win32") == ""
    assert composed_letter("\uff53") == "S" and composed_letter("す") == ""  # full width s


def _cyrillic_s() -> QKeyEvent:
    """The S key pressed on a Cyrillic layout."""
    virtual = {"win32": 0x53, "darwin": 0x01}.get(sys.platform, 0)
    scan = 0 if sys.platform in ("win32", "darwin") else 39
    return QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_unknown, Qt.KeyboardModifier.NoModifier,
                     scan, virtual, 0, "ы")  # fmt: skip


def test_filter_runs_the_latin_shortcut_and_says_when_paused(qtbot: QtBot) -> None:
    ran: list[str] = []
    paused: list[bool] = []
    keys = KeyPositionFilter(lambda k: ran.append(k) or True, lambda: paused.append(True))
    view = QWidget()
    qtbot.addWidget(view)
    press = _cyrillic_s()
    assert keys.eventFilter(view, press)
    assert ran == ["S"]
    compose = QInputMethodEvent("す", [])
    assert not keys.eventFilter(view, compose) and paused == [True]
    typed = QLineEdit()
    qtbot.addWidget(typed)
    assert not keys.eventFilter(typed, press)  # typing in a box is left alone


def test_a_letter_typed_in_a_box_goes_there_and_not_to_a_shortcut(
    qtbot: QtBot, qapp: QApplication
) -> None:
    # The press comes in through the window, as from the keyboard (D3002).
    ran: list[str] = []
    keys = KeyPositionFilter(lambda k: ran.append(k) or True, lambda: None)
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    box, view = QLineEdit(), QWidget()
    view.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    layout.addWidget(box)
    layout.addWidget(view)
    window.show()
    qtbot.waitExposed(window)
    window.activateWindow()
    keys.follow_focus(qapp)
    box.setFocus()
    qtbot.waitUntil(lambda: qapp.focusWidget() is box)
    qapp.sendEvent(window.windowHandle(), _cyrillic_s())
    assert box.text() == "ы" and ran == []
    view.setFocus()
    qapp.sendEvent(window.windowHandle(), _cyrillic_s())
    assert box.text() == "ы" and ran == ["S"]
    qapp.focusChanged.disconnect(keys._focus_changed)


def test_the_filter_sees_the_focus_widget_and_no_other(qtbot: QtBot) -> None:
    """On the whole app it was called for every event of every widget: opening the Hole
    panel sent it 11,000 events (D3044)."""
    seen: list[object] = []

    class _Counting(KeyPositionFilter):
        def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
            seen.append(obj)
            return super().eventFilter(obj, event)

    app = QApplication.instance()
    assert isinstance(app, QApplication)
    host, ran = QWidget(), []
    qtbot.addWidget(host)
    row = QHBoxLayout(host)
    view, other = QPushButton("a"), QPushButton("b")
    row.addWidget(view)
    row.addWidget(other)
    host.show()
    host.activateWindow()
    qtbot.waitUntil(lambda: QApplication.activeWindow() is host, timeout=5000)
    view.setFocus()
    keys = _Counting(lambda k: ran.append(k) or True, lambda: None)
    keys.follow_focus(app)
    virtual = {"win32": 0x53, "darwin": 0x01}.get(sys.platform, 0)
    scan = 0 if sys.platform in ("win32", "darwin") else 39

    def press(target: QWidget) -> None:
        event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_unknown,
                          Qt.KeyboardModifier.NoModifier, scan, virtual, 0, "ы")  # fmt: skip
        QApplication.sendEvent(target, event)

    press(view)
    assert ran == ["S"]
    other.setFocus()
    press(other)
    assert ran == ["S", "S"]
    seen.clear()
    view.setText("another label")
    view.resize(view.width() + 9, view.height())
    QApplication.processEvents()
    assert view not in seen and host not in seen
    other.deleteLater()  # the watched widget goes away: the next one is watched
    QApplication.sendPostedEvents(other, QEvent.Type.DeferredDelete)
    view.setFocus()
    press(view)
    assert ran == ["S", "S", "S"]
    app.focusChanged.disconnect(keys._focus_changed)
