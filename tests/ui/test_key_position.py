"""Shortcuts with an input method or a non Latin layout (TR354, D2020)."""

from __future__ import annotations

import sys

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QInputMethodEvent, QKeyEvent
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QVBoxLayout, QWidget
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


def test_the_filter_is_only_asked_about_the_focused_widget(
    qtbot: QtBot, qapp: QApplication
) -> None:
    # On the whole app it cost a third of the time a panel takes to open (D3002).
    seen: list[object] = []

    class Counting(KeyPositionFilter):
        def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802
            seen.append(obj)
            return super().eventFilter(obj, event)

    keys = Counting(lambda _k: True, lambda: None)
    keys.follow_focus(qapp)
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    labels = [QLabel(str(n)) for n in range(20)]
    for label in labels:
        layout.addWidget(label)
    window.show()
    qapp.processEvents()
    assert not any(label in seen for label in labels)
    qapp.focusChanged.disconnect(keys._focus_changed)
