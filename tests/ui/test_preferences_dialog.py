"""Preferences dialog."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QDialogButtonBox, QLabel
from pytestqt.qtbot import QtBot

from fdcad.core.units import UnitSystem
from fdcad.ui.preferences.dialog import PreferencesDialog
from fdcad.ui.preferences.settings import Navigation, Settings, Theme


def _settings(tmp_path: Path) -> Settings:
    return Settings(QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat))


def test_empty_messages_take_one_row_and_skip_tab(qtbot: QtBot, tmp_path: Path) -> None:
    dialog = PreferencesDialog(_settings(tmp_path))
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.waitUntil(dialog.isActiveWindow)
    assert not dialog.hidden_messages.isVisible()
    assert not dialog.show_again.isVisible()
    assert dialog.no_hidden_messages.isVisible()
    assert dialog.no_hidden_messages.text() == "None"
    # One heading, beside None: the list's own label row is hidden with it.
    headings = [
        label
        for label in dialog.findChildren(QLabel)
        if label.isVisible() and label.text() == "Hidden messages"
    ]
    assert len(headings) == 1
    assert abs(headings[0].y() - dialog.no_hidden_messages.y()) <= 4
    dialog.fraction_box.setFocus()
    qtbot.keyClick(dialog.fraction_box, Qt.Key.Key_Tab)
    assert dialog.colour_safe_box.hasFocus()


def test_restore_last_message_and_cancel(qtbot: QtBot, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    settings.hide_message("low_disk")
    settings.hide_message("low_memory")
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.waitUntil(dialog.isActiveWindow)
    dialog.fraction_box.setFocus()
    qtbot.keyClick(dialog.fraction_box, Qt.Key.Key_Tab)
    assert dialog.hidden_messages.hasFocus()
    dialog.hidden_messages.setCurrentRow(0)
    qtbot.keyClick(dialog.hidden_messages, Qt.Key.Key_Tab)
    assert dialog.show_again.hasFocus()
    qtbot.keyClick(dialog.show_again, Qt.Key.Key_Space)
    assert dialog.hidden_messages.count() == 1
    assert dialog.hidden_messages.isVisible() and dialog.show_again.isVisible()
    assert not dialog.no_hidden_messages.isVisible()
    dialog.hidden_messages.clearSelection()
    qtbot.keyClick(dialog.show_again, Qt.Key.Key_Space)
    assert dialog.no_hidden_messages.isVisible()
    assert not dialog.hidden_messages.isVisible() and not dialog.show_again.isVisible()
    assert dialog.colour_safe_box.hasFocus()
    qtbot.keyClick(dialog.colour_safe_box, Qt.Key.Key_Backtab)
    assert dialog.fraction_box.hasFocus()
    dialog.buttons.button(QDialogButtonBox.StandardButton.Cancel).click()
    assert settings.hidden_messages == ["low_disk", "low_memory"]


def test_shortcut_bar_explains_pending_keys(qtbot: QtBot, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    settings.shortcut_overrides = {"ui.shortcut_bar": ["F12"]}
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.waitUntil(dialog.isActiveWindow)
    tabs = {dialog.tabs.tabText(i): i for i in range(dialog.tabs.count())}
    dialog.tabs.setCurrentIndex(tabs["Shortcut Bar"])
    bar = dialog.shortcut_bar
    assert bar.hint.isVisible() and "Press F12" in bar.hint.text()
    bar.lists["part"].setFocus()
    qtbot.keyClick(bar.lists["part"], Qt.Key.Key_Tab)
    assert bar.lists["sketch"].hasFocus()
    dialog.tabs.setCurrentIndex(tabs["Shortcuts"])
    editor = dialog.shortcuts
    editor.select("ui.shortcut_bar")
    editor.reset_all()
    assert "Press Q" in bar.hint.text()
    editor.assign_current("F12")
    assert "Q or F12" in bar.hint.text()
    editor.clear_current()
    assert "Shortcuts" in bar.hint.text() and "Press" not in bar.hint.text()
    editor.assign_current("F13")
    dialog.tabs.setCurrentIndex(tabs["Shortcut Bar"])
    assert "Press F13" in bar.hint.text()
    dialog.reject()
    assert settings.shortcut_overrides == {"ui.shortcut_bar": ["F12"]}


@pytest.mark.parametrize(
    ("label", "stored"),
    [
        ("Professional Light", "pro_light"),
        ("Professional Dark", "pro_dark"),
        ("Kiddo Light", "colour_light"),
        ("Kiddo Dark", "colour_dark"),
        ("Classic Light", "colour_classic_light"),
        ("Classic Dark", "colour_classic_dark"),
    ],
)
def test_theme_choice_round_trip(qtbot: QtBot, tmp_path: Path, label: str, stored: str) -> None:
    settings = _settings(tmp_path)
    settings.store.setValue("appearance/theme", "unknown")
    assert settings.theme is Theme.PRO_LIGHT
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    dialog.theme_box.setCurrentText(label)
    dialog.accept()
    assert settings.store.value("appearance/theme") == stored
    assert _settings(tmp_path).theme is Theme(stored)


def test_shows_current_values(qtbot: QtBot, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    settings.theme = Theme.DARK
    settings.autosave_minutes = 7
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    assert dialog.theme_box.currentData() is Theme.DARK
    assert dialog.autosave_box.value() == 7
    assert dialog.units_box.currentData() is UnitSystem.MM
    assert dialog.windowTitle() == "Preferences"


def test_ok_saves_values(qtbot: QtBot, tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    dialog.units_box.setCurrentIndex(dialog.units_box.findData(UnitSystem.IN))
    dialog.navigation_box.setCurrentIndex(dialog.navigation_box.findData(Navigation.TRACKPAD))
    dialog.autosave_box.setValue(12)
    dialog.accept()
    assert settings.default_units is UnitSystem.IN
    assert settings.navigation is Navigation.TRACKPAD
    assert settings.autosave_minutes == 12


def test_preferences_leave_no_dialog_behind(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Round 10a (D599): every open left a hidden dialog of about 300 widgets, so each
    # later theme change restyled more of them (Preferences OK took 80 s in the sweep).
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QDialog

    from fdcad.ui.main_window.window import MainWindow

    monkeypatch.setenv("FDCAD_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("FDCAD_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(QDialog, "exec", lambda self: 0)
    win = MainWindow(_settings(tmp_path))
    qtbot.addWidget(win)
    for _ in range(3):
        win.preferences()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not win.findChildren(PreferencesDialog)


def test_pick_distance_is_saved_and_scales_picking(qtbot: QtBot, tmp_path: Path) -> None:
    """TR313 (D917)."""
    from fdcad.ui.input import pick_size

    settings = _settings(tmp_path)
    assert settings.pick_size == "normal"
    dialog = PreferencesDialog(settings)
    qtbot.addWidget(dialog)
    assert dialog.pick_size_box.currentData() == "normal"
    dialog.pick_size_box.setCurrentIndex(dialog.pick_size_box.findData("large"))
    dialog.accept()
    assert settings.pick_size == "large"
    settings.store.setValue("selection/pick_size", "huge")  # unknown: Normal
    assert settings.pick_size == "normal"
    try:
        pick_size.set_size("large")
        assert pick_size.scale() == 1.5
        from fdcad.ui.sketch_tools.canvas import PICK_PX, SketchCanvas

        class _Fake:
            scale = 2.0

        assert SketchCanvas.tolerance.fget(_Fake()) == PICK_PX * 1.5 / 2.0  # type: ignore[attr-defined]
    finally:
        pick_size.set_size("normal")
