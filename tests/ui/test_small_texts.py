"""Texts that read badly in the user test (finding 19)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PySide6.QtWidgets import QFileDialog, QMessageBox
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import new_document
from fdcad.ui import strings, strings_config
from fdcad.ui.main_window.status_bar import sketch_state
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.session import DocumentSession
from fdcad.ui.sheet_metal import flow
from tests.core.features.test_features import plate
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def _open(qtbot: QtBot, window: MainWindow, doc: Any = None) -> DocumentTab:
    session = DocumentSession(doc or plate()[0], None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        return window.add_session(session)


def test_counts_read_well_for_one() -> None:
    text = strings.SKETCH_STATUS["under"].format(dof=1)
    assert "1 degrees" not in text and sketch_state(text) == "under"
    assert "(s)" not in strings.SELECTED_COUNT
    assert "&" not in strings.SAVE_AS_TITLE  # the title of the file dialog


def test_counts_of_one_and_none_read_well() -> None:
    values = strings_config.configured_values
    assert values(0) == "No configured values"
    assert (values(1), values(2)) == ("1 configured value", "2 configured values")
    assert "1 part with" in strings.recovery(1) and "2 parts with" in strings.recovery(2)


def test_file_dialog_titles_have_no_menu_marks(
    qtbot: QtBot, window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Open and Export dialogs were called "&Open..." and "&Export"."""
    titles: list[str] = []

    def choose(_parent: Any, title: str, *_rest: Any) -> tuple[str, str]:
        titles.append(title)
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", choose)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", choose)
    _open(qtbot, window)
    assert window.commands.trigger("file.open")
    window.export("stl")
    assert titles == ["Open", "Export"]


def test_a_note_after_an_export_starts_a_new_sentence() -> None:
    assert strings.with_notes("Exported box.stl", "", "Bodies 1 and 2 overlap.") == (
        "Exported box.stl. Bodies 1 and 2 overlap."
    )
    assert strings.with_notes("Exported box.stl", "", "") == "Exported box.stl"


def test_the_body_count_goes_with_the_last_part(qtbot: QtBot, window: MainWindow) -> None:
    first = _open(qtbot, window)
    assert window.bodies.text() == "1 body"
    _open(qtbot, window, new_document())
    assert window.bodies.text() == ""
    window.tabs.setCurrentWidget(first)
    assert window.bodies.text() == "1 body"
    while window.tabs.count():
        assert window.close_tab(0, ask=False)
        if window.current is None:
            break
    assert window.bodies.text() == ""


def test_closing_a_part_never_saved_does_not_name_a_last_save(
    qtbot: QtBot, window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []

    def question(_parent: Any, _title: str, text: str, *_rest: Any) -> Any:
        asked.append(text)
        return QMessageBox.StandardButton.Cancel

    monkeypatch.setattr(QMessageBox, "question", question)
    tab = _open(qtbot, window)
    window._ask_unsaved(window.tabs.indexOf(tab))
    tab.session.path = Path("box.fdprt")
    window._ask_unsaved(window.tabs.indexOf(tab))
    assert "last save" not in asked[0] and "never been saved" in asked[0]
    assert "last save" in asked[1]


def test_a_sheet_metal_message_names_the_button(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    said = []
    for run in (
        flow.toggle_flatten,
        flow.edit_parameters,
        flow.load_bend_table,
        flow.load_gauge_table,
    ):
        assert not run(window)
        said.append(window.status.text().split(" needs ")[0])
    assert said == ["Flatten", "Sheet Metal Parameters", "Load Bend Table", "Load Gauge Table"]


def test_showing_a_body_again_says_so(qtbot: QtBot, window: MainWindow) -> None:
    """The status bar went on saying that it is hidden."""
    tab = _open(qtbot, window)
    display = window.body_display
    display.set_hidden(tab, [0], True)
    assert "Body 1 is hidden" in window.status.text()
    display.set_hidden(tab, [0], False)
    assert window.status.text() == "Body 1 is shown."


def test_the_buttons_of_the_configurations_panel_are_not_cut(
    qtbot: QtBot, window: MainWindow
) -> None:
    _open(qtbot, window)
    panel = window.configurations  # type: ignore[attr-defined]
    layout = panel.layout()
    assert layout is not None
    buttons = list(panel.buttons.values())
    pairs = [sum(b.sizeHint().width() for b in buttons[i : i + 2]) for i in range(0, 8, 2)]
    margins = layout.contentsMargins()
    room = max(pairs) + layout.spacing() + margins.left() + margins.right()
    assert panel.minimumSizeHint().width() <= room + 2  # not the widest of each column
