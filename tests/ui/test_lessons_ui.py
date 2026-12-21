"""The lessons window ticks steps from the part (TR291 item 2, D2505)."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QLabel, QScrollArea
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import new_document
from fdcad.core.sketch.model import Sketch
from fdcad.ui.help.lessons import FINISHED, RESUMED, TICK, load_progress, save_progress
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.session import DocumentSession
from tests.core.features.test_features import add_extrude, add_sketch, rect
from tests.ui.test_main_window import _folders, window

__all__ = ["_folders", "window"]


@pytest.mark.parametrize("copy", [False, True], ids=["saved", "untitled"])
def test_finished_part_credit(qtbot: QtBot, window: MainWindow, copy: bool) -> None:
    panel = window.help.show_lessons()
    path = Path(__file__).parents[2] / "samples" / "enclosure.fdprt"
    if copy:
        window.open_sample(path)
    else:
        window.open_path(path)
    tab = window.current
    assert tab is not None
    qtbot.waitUntil(lambda: tab.session.report is not None, timeout=20000)
    expected = {0, 1, 2, 3} if copy else {0, 1, 2, 3, 4}
    assert panel.done() == expected
    assert (panel.note.text() == FINISHED) is (not copy)
    assert any(
        "finished part" in label.text() and "New Part" in label.text()
        for label in panel.findChildren(QLabel)
        if label.isVisible()
    )
    panel.choice.setCurrentIndex(1)
    assert panel.done() == {0}
    panel.resume_button.click()
    again = window.help.show_lessons()
    assert again.lesson.key == "holes_patterns" and again.done() == {0}
    again.over_button.click()
    assert again.done() == set()
    assert load_progress(window.settings.store) == {"first_part": expected}


@pytest.mark.parametrize("lesson", [0, 1])
def test_wrapped_steps_scroll_above_buttons(qtbot: QtBot, window: MainWindow, lesson: int) -> None:
    panel = window.help.show_lessons()
    panel.choice.setCurrentIndex(lesson)
    panel.progress[panel.lesson.key] = {0}  # The second step is now bold.
    panel.check()
    panel.resize(320, panel.minimumSizeHint().height())
    area = panel.findChild(QScrollArea)
    assert area is not None
    bar = area.verticalScrollBar()

    def steps_fit() -> None:
        assert bar.maximum() > 0
        assert area.horizontalScrollBar().maximum() == 0
        for label in panel.step_labels:
            assert label.isVisible()
            assert label.height() >= label.heightForWidth(label.width()) > 0

    qtbot.waitUntil(steps_fit)
    area.ensureWidgetVisible(panel.step_labels[-1], 0, 0)
    assert bar.value() > 0
    assert not panel.step_labels[-1].visibleRegion().isEmpty()
    for button in (panel.resume_button, panel.over_button):
        assert button.geometry().top() > area.geometry().bottom()
        assert panel.rect().contains(button.geometry())
    panel.over_button.click()
    assert bar.value() == 0
    bar.setValue(bar.maximum())
    panel.choice.setCurrentIndex(1 - lesson)
    assert bar.value() == 0


def test_progress_round_trip(window: MainWindow) -> None:
    store = window.settings.store
    save_progress(store, {"first_part": {0, 2}, "unknown": {1}})
    assert load_progress(store) == {"first_part": {0, 2}}
    store.setValue("help/lessons", "{broken")
    assert load_progress(store) == {}


def test_steps_tick_and_resume_later(qtbot: QtBot, window: MainWindow) -> None:
    assert "lessons" in window.help.actions
    panel = window.help.show_lessons()
    assert panel.isVisible() and panel.lesson.key == "first_part"
    doc = new_document()
    s = Sketch()
    rect(s, 0, 0, 30, 20)
    sk = add_sketch(doc, s, {"feature": "f2"})
    add_extrude(doc, sk, 4.0)
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        window.add_session(session)
    qtbot.waitUntil(lambda: panel.done() == {0, 2}, timeout=5000)
    assert panel.step_labels[0].text().startswith(TICK)
    panel.resume_later()
    assert not panel.isVisible() and window.status.text() == RESUMED
    again = window.help.show_lessons()
    assert again is panel and again.done() == {0, 2}
    assert load_progress(window.settings.store)["first_part"] == {0, 2}
    panel.start_over()
    assert panel.done() == set()
    panel.progress["first_part"] = set(range(len(panel.lesson.steps)))
    panel.check()
    assert panel.note.text() == FINISHED
    session.wait()


def test_welcome_offers_the_lessons(window: MainWindow) -> None:
    dialog = window.help.show_welcome()
    assert dialog is not None and not dialog.lessons_button.isHidden()
    dialog.lessons_button.click()
    assert not dialog.isVisible()
    assert window.help.lessons is not None and window.help.lessons.isVisible()
    window.help.lessons.resume_later()
