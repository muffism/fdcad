"""A new text in the status bar lays nothing else out again (D2987)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from fdcad.ui.main_window.status_bar import StillLabel
from fdcad.ui.preferences.settings import Theme
from fdcad.ui.themes import app_style, theme
from tests.ui.sweep_support import close_window, make_window


class _Requests(QObject):
    """Counts how often the window is asked to lay itself out."""

    count = 0

    def eventFilter(self, _watched: QObject, event: QEvent) -> bool:  # noqa: N802
        self.count += event.type() == QEvent.Type.LayoutRequest
        return False


def test_status_texts_do_not_lay_the_window_out(qtbot: QtBot, tmp_path: Path) -> None:
    window = make_window(tmp_path)
    window.resize(1200, 800)
    window.coords.setText("X -100.00  Y -100.00  Z -100.00")
    qtbot.wait(50)
    for _ in range(5):
        QApplication.processEvents()
    requests = _Requests()
    window.installEventFilter(requests)
    window.statusBar().installEventFilter(requests)
    for step in range(20):
        window.status.setText(f"Rebuilding Hole {step} ({step} of 318)")
        window.coords.setText(f"X {step}.25  Y -{step}.00  Z {3 * step}.10")
        QApplication.sendPostedEvents()
    window.removeEventFilter(requests)
    window.statusBar().removeEventFilter(requests)
    status, coords, bar = window.status, window.coords, window.statusBar()
    shown = status.width() > 200 and status.isVisible() and status.height() > 8
    left = coords.mapTo(bar, coords.rect().topLeft()).x()
    fits = coords.width() >= coords.sizeHint().width()
    beside = left >= status.mapTo(bar, status.rect().topRight()).x()
    coords.setText("")
    gone = coords.place.width() == 0
    close_window(window)
    # 39 before: every step laid the bar and the window out, which took 5 ms. The
    # coordinates give room back once, when they get much shorter.
    assert requests.count <= 2
    assert shown and fits and beside and gone


def test_the_first_text_has_its_room(qtbot: QtBot) -> None:
    """Without a style sheet to come, the label was 0 high until its text changed."""
    for fills in (True, False):
        label = StillLabel("Ready", fills)
        qtbot.addWidget(label.place)
        assert label.place.height() >= label.sizeHint().height() > 0
        assert fills or label.place.width() >= label.sizeHint().width()


def test_coordinates_keep_digits_of_one_width(qtbot: QtBot, tmp_path: Path) -> None:
    """Also after another theme, which gives every widget its font again."""
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    font, figures = QFont(app.font()), QFont.Tag("tnum")
    window = make_window(tmp_path)
    try:
        for name in (Theme.LIGHT, Theme.DARK, Theme.LIGHT):
            theme.apply_theme(app, name)
            app.processEvents()
            assert window.coords.font().featureValue(figures) == 1
            size = window.coords.font().pointSizeF()
            assert size == window.status.font().pointSizeF()
    finally:
        close_window(window)
        app_style._uninstall()
        app.setStyleSheet("")
        app.setPalette(app.style().standardPalette())
        app.setFont(font)
        theme._forced = None
