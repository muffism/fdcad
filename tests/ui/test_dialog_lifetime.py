"""Exercise the two Mac list destruction paths after test_panel_presets.py (IDEAS 85)."""

from __future__ import annotations

from pathlib import Path

import pytest
import shiboken6
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog, QWidget
from pytestqt.qtbot import QtBot

from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.preferences.dialog import PreferencesDialog
from tests.ui.sweep_support import close_window, install_dialogs, make_window, pump
from tests.ui.test_app_sweep import _new_part, _start_sketch


def _visit_shortcuts(dialog: PreferencesDialog) -> None:
    def show_page(editor: QWidget) -> None:
        tabs = dialog.tabs
        tabs.setCurrentIndex(
            next(i for i in range(tabs.count()) if tabs.widget(i).isAncestorOf(editor))
        )

    show_page(dialog.shortcuts)
    dialog.shortcuts.table.selectRow(0)
    assert dialog.shortcuts.table.currentRow() == 0
    show_page(dialog.shortcut_bar)
    for context in ("part", "sketch"):
        items = dialog.shortcut_bar.lists[context]
        items.setCurrentRow(0)
        assert items.currentRow() == 0


def _select_relations(window: MainWindow) -> None:
    mode = window.sketch_mode
    assert mode is not None and mode.canvas is not None and mode.panel is not None
    canvas = mode.canvas
    rows = mode.panel.existing
    sketch = canvas.edit.sketch
    line = sketch.add_line(0, 0, 20, 0)
    index = len(sketch.relations)
    sketch.relate("horizontal", line)
    canvas.changed()
    # Clear a populated list, refill it and leave a row for panel destruction.
    for selection in ([index], [], [index]):
        canvas.select_relations(selection)
        assert [rows.item(i).data(256) for i in range(rows.count())] == selection
    assert mode.cancel()
    pump()
    assert not shiboken6.isValid(rows)


def test_dialog_and_sketch_list_lifetime(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Alternate Cancel and OK, draining deferred deletes after each close."""
    monkeypatch.setenv("FDCAD_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("FDCAD_DATA_DIR", str(tmp_path / "data"))
    # Keep the real modal loop for Preferences. Answer the discard prompt automatically.
    modal_exec = QDialog.exec
    install_dialogs(monkeypatch)
    closed: list[int] = []
    destroyed: list[str] = []

    def visit(dialog: PreferencesDialog) -> int:
        # Observe deletion without keeping the wrappers alive through the event loop.
        dialog.destroyed.connect(lambda: destroyed.append("dialog"))
        for context, items in dialog.shortcut_bar.lists.items():
            items.destroyed.connect(lambda _obj=None, name=context: destroyed.append(name))
        _visit_shortcuts(dialog)
        QTimer.singleShot(0, dialog.accept if len(closed) % 2 else dialog.reject)
        result = modal_exec(dialog)
        closed.append(result)
        return result

    monkeypatch.setattr(PreferencesDialog, "exec", visit)
    window = make_window(tmp_path)
    try:
        tab = _new_part(window)
        for _ in range(4):
            window.preferences()
            pump()
            assert sorted(destroyed) == ["dialog", "part", "sketch"]
            destroyed.clear()
            _start_sketch(window, tab)
            _select_relations(window)
        assert closed == [0, 1, 0, 1]
    finally:
        close_window(window)
        pump()
    assert not shiboken6.isValid(window)
