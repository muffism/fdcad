"""The start page with recent parts, pins and pictures (TR218 item 2, D2504)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QLabel
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import new_document
from fdcad.core.io import fdef
from fdcad.core.io.thumbnail import set_thumbnail
from fdcad.ui.main_window import start_page
from fdcad.ui.main_window.start_page import PINNED_MARK, entries
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from tests.ui.test_main_window import _folders, window
from tests.ui.test_ui_polish_controls import styled

__all__ = ["_folders", "styled", "window"]

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def _png() -> bytes:
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage

    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(QColor("#3366cc"))
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data().data())


def test_entries_put_pins_first() -> None:
    assert entries(["a", "b", "c"], ["c", "z"]) == [
        ("c", True),
        ("z", True),
        ("a", False),
        ("b", False),
    ]


def test_shown_with_no_part_and_lists_pictures(
    qtbot: QtBot, window: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = window.start_page
    assert window.tabs.count() == 0 and page.isVisible()
    doc = new_document()
    set_thumbnail(doc, _png())
    first, second = tmp_path / "first.fdprt", tmp_path / "second.fdprt"
    fdef.save(doc, first)
    fdef.save(new_document(), second)
    window.settings.add_recent(str(second))
    window.settings.add_recent(str(first))
    page.refresh()
    names = [page.list.item(i).text() for i in range(page.list.count())]
    assert names == ["first", "second"]
    assert not page.list.item(0).icon().isNull()
    page.pin(str(second), True)
    assert page.list.item(0).text() == PINNED_MARK + "second"
    menu = page.menu_for(page.list.item(0))
    assert [a.text() for a in menu.actions()] == [
        "Open",
        "Unpin",
        "Remove from List",
        "Show in Folder",
    ]
    shown: list[Path] = []
    monkeypatch.setattr(start_page, "open_folder", lambda p: shown.append(p) or True)
    page.menu_for(page.list.item(0)).actions()[3].trigger()
    assert shown == [second]
    page.remove(str(second))
    assert page.list.count() == 1 and str(second) not in window.settings.recent_files
    page.open(str(tmp_path / "gone.fdprt"))
    assert "no longer on disk" in window.status.text()
    with qtbot.waitSignal(window.tabs.currentChanged, timeout=20000):
        page.list.itemActivated.emit(page.list.item(0))
    assert window.tabs.count() == 1 and not page.isVisible()
    tab = window.tabs.widget(0)
    assert isinstance(tab, DocumentTab)
    tab.session.wait()


def test_save_keeps_a_picture(window: MainWindow, tmp_path: Path) -> None:
    from fdcad.core.io.thumbnail import read_thumbnail
    from fdcad.ui.main_window.start_page import cache_folder, keep_thumbnail, saved

    class _View:
        def render_image(self, w: int, h: int):  # type: ignore[no-untyped-def]
            from PySide6.QtGui import QColor, QImage

            image = QImage(w, h, QImage.Format.Format_RGB32)
            image.fill(QColor("#cc6633"))
            return image

    class _Session:
        document = new_document()

    class _Tab:
        viewport = _View()
        session = _Session()

    path = tmp_path / "c.fdprt"
    png = keep_thumbnail(_Tab(), path)  # type: ignore[arg-type]
    assert png is not None and png.startswith(PNG_HEADER)
    assert "thumbnail" in _Session.document.extra
    saved(path, png)
    assert read_thumbnail(cache_folder(), path) == png


@pytest.fixture
def no_file_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opening the empty page and Lessons needs neither samples nor pictures."""
    from fdcad.core.io import thumbnail
    from fdcad.samples import location

    def unexpected(*args: object) -> None:
        pytest.fail(f"Unexpected sample or thumbnail lookup: {args}")

    monkeypatch.setattr(location, "sample_files", unexpected)
    monkeypatch.setattr(thumbnail, "read_thumbnail", unexpected)


@pytest.mark.usefixtures("no_file_reads")
def test_empty_page_offers_samples_and_lessons(qtbot: QtBot, window: MainWindow) -> None:
    page = window.start_page
    group = page.empty
    assert window.tabs.count() == 0 and group.isVisible()
    assert [label.text() for label in group.findChildren(QLabel)] == [
        "Explore a sample or start a lesson",
        "No recent parts yet. You can drop a part file here.",
    ]
    assert group.samples.text() == "Open Sample" and group.lessons.text() == "Lessons"
    assert page.new_button.property("main")
    assert not group.samples.property("main") and not group.lessons.property("main")
    assert window.help.lessons is None and not window.sample_menu.actions()
    qtbot.mouseClick(group.lessons, Qt.MouseButton.LeftButton)
    assert window.help.lessons is not None and window.help.lessons.isVisible()
    assert window.tabs.count() == 0


def test_keyboard_opens_sample_copy(qtbot: QtBot, window: MainWindow) -> None:
    page = window.start_page
    group = page.empty
    menu = window.sample_menu
    assert group.samples.menu() is menu
    window.activateWindow()
    page.new_button.setFocus()
    qtbot.waitUntil(page.new_button.hasFocus)
    qtbot.keyClick(page.new_button, Qt.Key.Key_Tab)
    assert group.samples.hasFocus()
    qtbot.keyClick(group.samples, Qt.Key.Key_Tab)
    assert group.lessons.hasFocus()
    qtbot.keyClick(group.lessons, Qt.Key.Key_Backtab)
    assert group.samples.hasFocus()

    def choose() -> None:
        try:
            menu.setActiveAction(next(a for a in menu.actions() if a.text() == "Bracket"))
            qtbot.keyClick(menu, Qt.Key.Key_Return)
        finally:
            menu.close()

    menu.aboutToShow.connect(lambda: QTimer.singleShot(0, choose))
    qtbot.keyClick(group.samples, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: window.current is not None)
    assert window.current is not None and window.current.session.path is None
    assert window.current.session.name == "Bracket" and not page.isVisible()


def test_drop_on_group_and_remove_last_recent(window: MainWindow, tmp_path: Path) -> None:
    from tests.ui.test_file_drop import _mime, _send

    page = window.start_page
    group = page.empty
    part = tmp_path / "plate.fdprt"
    fdef.save(new_document(), part)
    for widget in (group, group.samples, group.lessons):
        assert not widget.acceptDrops()
    assert _send(group.samples, _mime(part)) == (True, True)
    assert window.current is not None and window.current.session.path == part
    assert window.close_tab(0, ask=False)
    assert page.list.isVisible() and page.list.count() == 1 and page.drop_hint.isVisible()
    assert not group.isVisible() and not group.samples.isVisible()
    page.remove(str(part))
    assert group.samples.isVisible() and group.lessons.isVisible()
    assert not page.list.isVisible() and not page.drop_hint.isVisible()


@pytest.mark.usefixtures("styled")
def test_start_choices_stack_before_they_clip(qtbot: QtBot, window: MainWindow) -> None:
    group = window.start_page.empty
    buttons = (group.samples, group.lessons)
    wide = group.width()
    margins = group.width() - group.contentsRect().width()
    group.setFixedWidth(max(button.sizeHint().width() for button in buttons) + margins + 32)
    QApplication.processEvents()
    assert group.samples.geometry().bottom() < group.lessons.y()
    for button in buttons:
        assert button.width() >= button.sizeHint().width()
        assert group.contentsRect().contains(button.geometry())
    group.setFixedWidth(wide)
    qtbot.waitUntil(lambda: group.samples.y() == group.lessons.y())
    assert group.samples.geometry().right() < group.lessons.x()


def test_the_list_leaves_file_drops_to_the_window(window: MainWindow) -> None:
    page = window.start_page
    assert not page.list.acceptDrops() and not page.list.viewport().acceptDrops()


def test_parts_with_the_same_name_show_their_folder(
    qtbot: QtBot, window: MainWindow, tmp_path: Path
) -> None:
    page = window.start_page
    for folder in ("jigs", "spares"):
        (tmp_path / folder).mkdir()
        fdef.save(new_document(), tmp_path / folder / "bracket.fdprt")
        window.settings.add_recent(str(tmp_path / folder / "bracket.fdprt"))
    fdef.save(new_document(), tmp_path / "plate.fdprt")
    window.settings.add_recent(str(tmp_path / "plate.fdprt"))
    page.refresh()
    names = [page.list.item(i).text() for i in range(page.list.count())]
    assert names == ["plate", "bracket (spares)", "bracket (jigs)"]
