"""Help menu and first run welcome (D551 to D554)."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QTextDocument
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel, QScrollArea
from pytestqt.qtbot import QtBot

from fdcad import __version__
from fdcad.ui import strings_help as text
from fdcad.ui.help.dialogs import AboutDialog, GuideWindow, ShortcutsDialog, shortcut_rows
from fdcad.ui.help.paths import guide_dir, license_files
from fdcad.ui.help.welcome import WelcomeDialog
from fdcad.ui.input.commands import COMMANDS, ShortcutMap
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.preferences.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FDCAD_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("FDCAD_DATA_DIR", str(tmp_path / "data"))


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat))


@pytest.fixture
def window(qtbot: QtBot, settings: Settings) -> Iterator[MainWindow]:
    win = MainWindow(settings)
    win.show()
    win.finish_setup()
    yield win
    while win.tabs.count():
        tab = win.tabs.widget(0)
        assert isinstance(tab, DocumentTab)
        tab.session.cancel_rebuild()
        tab.session.wait()
        tab.autosaver.discard()
        win.tabs.removeTab(0)
    win.close()
    win.deleteLater()


def test_help_menu_lists_the_four_commands(window: MainWindow) -> None:
    labels = [a.text() for a in window.help.actions.values()]
    from fdcad.ui.help.lessons import MENU as LESSONS  # TR291 item 2 (D2505)

    assert labels == [
        text.WELCOME,
        LESSONS,
        text.USER_GUIDE,
        text.SHORTCUTS,
        text.WHATS_NEW,
        text.ABOUT,
    ]


def test_welcome_shows_once_and_reopens_from_help(
    window: MainWindow, settings: Settings, qtbot: QtBot
) -> None:
    assert settings.welcome_seen is False
    dialog = window.help.first_run()
    assert dialog is not None and dialog.isVisible()
    assert not dialog.isModal()
    dialog.reject()  # dismiss
    assert settings.welcome_seen is True
    settings.store.sync()
    window.close()
    reopened = MainWindow(
        Settings(QSettings(settings.store.fileName(), QSettings.Format.IniFormat))
    )
    qtbot.addWidget(reopened)
    reopened.show()
    reopened.finish_setup()
    assert reopened.help.first_run() is None
    reopened.help.actions["welcome"].trigger()
    assert reopened.help.welcome is not None and reopened.help.welcome.isVisible()
    reopened.help.welcome.close()


def test_welcome_starts_with_new_part_but_leaves_creation_to_the_user(window: MainWindow) -> None:
    dialog = window.help.first_run()
    assert dialog is not None
    assert dialog.intro.isVisible()
    assert dialog.intro.text() == (
        "Choose New Part and confirm the units. Skip this step if a part is open. "
        "Press S for Sketch and pick a plane or a flat face."
    )
    assert dialog.start_button.text() == "Close Welcome"
    dialog.start_button.click()
    assert not dialog.isVisible() and window.settings.welcome_seen
    assert window.tabs.count() == 0 and window.start_page.isVisible()


@pytest.mark.parametrize("from_file", [False, True])
def test_welcome_with_a_part_open_at_start(window: MainWindow, from_file: bool) -> None:
    from fdcad.ui.session import DocumentSession

    if from_file:
        window.open_path(ROOT / "samples" / "bracket.fdprt")
    else:
        blank = DocumentSession.new(window.settings.default_units, window)
        blank.auto_blank = True
        window.add_session(blank)
    tab = window.current
    assert tab is not None
    dialog = window.help.first_run()
    assert dialog is not None and not dialog.isModal()
    assert dialog.intro.isVisible()
    assert "Skip this step if a part is open. Press S for Sketch" in dialog.intro.text()
    dialog.start_button.click()
    assert window.tabs.count() == 1 and window.current is tab
    assert not window.start_page.isVisible()
    assert window.help.first_run() is None


def test_welcome_keyboard_and_reopen_on_a_short_screen(window: MainWindow, qtbot: QtBot) -> None:
    dialog = window.help.show_welcome()
    dialog.resize(560, 260)
    area = dialog.findChild(QScrollArea)
    assert area is not None
    qtbot.waitUntil(area.verticalScrollBar().isVisible)
    assert window.help.guide is None and window.help.lessons is None
    assert dialog.start_button.isDefault()
    assert dialog.focusWidget() is area
    QTest.keyClick(area, Qt.Key.Key_Return)
    assert not dialog.isVisible() and window.settings.welcome_seen
    assert window.tabs.count() == 0

    window.help.show_welcome()
    assert dialog.focusWidget() is area
    bar = area.verticalScrollBar()
    bar.setValue(bar.maximum())
    # Follow the platform's button order.
    buttons = (dialog.start_button, dialog.guide_button, dialog.lessons_button)
    for button in sorted(buttons, key=lambda b: b.x()):
        assert button.isVisible() and button.visibleRegion().boundingRect() == button.rect()
        QTest.keyClick(dialog, Qt.Key.Key_Tab)
        assert dialog.focusWidget() is button
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert not dialog.isVisible()
    window.help.actions["welcome"].trigger()
    assert bar.value() == 0
    assert dialog.focusWidget() is area
    assert dialog.start_button.isDefault()
    assert window.help.guide is None and window.help.lessons is None
    dialog.close()


def test_welcome_first_step_above_the_tour(qtbot: QtBot, settings: Settings) -> None:
    from fdcad.ui.themes.typography import Role, type_font

    dialog = WelcomeDialog(settings)
    qtbot.addWidget(dialog)
    dialog.show()
    area = dialog.findChild(QScrollArea)
    assert area is not None
    title = next(lab for lab in area.findChildren(QLabel) if lab.text() == "Make your first part")
    assert title.font().pointSizeF() == type_font(Role.DIALOG_TITLE).pointSizeF()
    card = dialog.intro.parentWidget()
    assert card is not None and card.objectName() == "panel_group"
    assert title.parentWidget() is card.parentWidget() is area.widget()
    assert title.geometry().bottom() < card.y() < dialog.sections[0].y()
    assert dialog.intro.visibleRegion().boundingRect() == dialog.intro.rect()


def test_closing_the_welcome_window_also_counts(qtbot: QtBot, settings: Settings) -> None:
    dialog = WelcomeDialog(settings)
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.close()
    assert settings.welcome_seen is True


def test_welcome_covers_the_five_topics(qtbot: QtBot, settings: Settings) -> None:
    dialog = WelcomeDialog(settings, open_guide=lambda: None)
    qtbot.addWidget(dialog)
    headings = [h for h, _ in text.WELCOME_SECTIONS]
    assert headings == [
        "Start a sketch",
        "The command tabs",
        "The left panel",
        "Preferences and themes",
        "The user guide",
    ]
    body = " ".join(b for _, b in text.WELCOME_SECTIONS)
    for word in ("Sketch", "shortcut", "Errors", "Preferences", "colours", "Help", "offline"):
        assert word in body


def test_welcome_identifies_both_sketch_controls_and_the_errors_badge(
    qtbot: QtBot, settings: Settings
) -> None:
    dialog = WelcomeDialog(settings)
    qtbot.addWidget(dialog)
    sketch, _, panel, *_ = dialog.sections
    assert "Exit Sketch at the upper left" in sketch.text()
    assert "check at the upper right" in sketch.text()
    assert "Hover over a tab" in panel.text()
    assert "Errors count includes warnings" in panel.text()


@pytest.mark.parametrize("point_size", [9.0, 13.0, 16.0])
def test_welcome_text_is_never_cut_off(qtbot: QtBot, settings: Settings, point_size: float) -> None:
    """Bug hunt F6: at the macOS system font size (13 pt) or larger, or in a small
    window, the welcome squeezed its paragraphs and cut off their lines."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    assert isinstance(app, QApplication)
    old = app.font()
    font = app.font()
    font.setPointSizeF(point_size)
    app.setFont(font)
    try:
        dialog = WelcomeDialog(settings, open_guide=lambda: None)
        qtbot.addWidget(dialog)
        for size in (None, (420, 300)):
            if size is None:
                dialog.show()
            else:
                dialog.resize(*size)
            qtbot.wait(10)
            labels = [lab for lab in dialog.findChildren(QLabel) if lab.wordWrap()]
            assert labels
            for label in labels:
                assert label.height() >= label.heightForWidth(label.width()), label.text()
        area = dialog.findChild(QScrollArea)
        assert area is not None
        if point_size == 9.0:  # opens big enough to need no scrolling at the usual size
            fresh = WelcomeDialog(settings, open_guide=lambda: None)
            qtbot.addWidget(fresh)
            fresh.show()
            qtbot.wait(10)
            fresh_area = fresh.findChild(QScrollArea)
            assert fresh_area is not None
            assert not fresh_area.verticalScrollBar().isVisible()
    finally:
        app.setFont(old)


def test_welcome_guide_button_opens_the_guide(window: MainWindow) -> None:
    dialog = window.help.show_welcome()
    dialog.guide_button.click()
    assert window.help.guide is not None and window.help.guide.isVisible()
    assert window.help.welcome is not None and not window.help.welcome.isVisible()
    window.help.guide.close()


def test_about_box_has_version_license_and_notices(qtbot: QtBot) -> None:
    dialog = AboutDialog()
    qtbot.addWidget(dialog)
    shown = " ".join(label.text() for label in dialog.labels)
    assert "GPL v3" in shown
    assert text.NOT_AFFILIATED in shown
    assert __version__ in text.ABOUT_HEADING.format(version=__version__)
    for row in range(dialog.documents.count()):
        dialog.show_document(row)
        assert "not in this installation" not in dialog.viewer.toPlainText()
    dialog.show_document(1)
    assert "FDCAD THIRD PARTY NOTICES" in dialog.viewer.toPlainText()
    assert text.ABOUT_COPYRIGHT in shown
    assert text.ABOUT_COPYRIGHT == "Copyright (C) 2026 the FDCAD contributors"


def test_about_link_opens_the_notices_and_the_source_offer(qtbot: QtBot) -> None:
    """D2867: Help, About links to the notices and the source offer."""
    dialog = AboutDialog()
    qtbot.addWidget(dialog)
    assert 'href="notices"' in dialog.notices_link.text()
    dialog.notices_link.linkActivated.emit("notices")
    assert dialog.tabs.currentIndex() == 1
    assert dialog.documents.currentItem().text() == text.LICENSE_DOCS["notices"]
    assert "PART 1. REQUIRED CREDITS" in dialog.viewer.toPlainText()
    dialog.notices_link.linkActivated.emit("offer")
    assert dialog.documents.currentItem().text() == text.LICENSE_DOCS["offer"]
    assert "Written offer" in dialog.viewer.toPlainText()


def test_not_affiliated_sentence_matches_the_readme() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert text.NOT_AFFILIATED in readme


def test_about_from_the_window_uses_the_new_box(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []

    def record_dialog(dialog: QDialog) -> int:
        seen.append(dialog.objectName())
        return 0

    monkeypatch.setattr(QDialog, "exec", record_dialog)
    window.help.actions["about"].trigger()
    window.about()
    assert seen == ["aboutDialog", "aboutDialog"]


def test_license_files_exist_in_source_and_build_layouts(tmp_path: Path) -> None:
    for path in license_files().values():
        assert path.is_file(), path
    built = license_files(tmp_path)
    assert built["lgpl3"] == tmp_path / "licenses" / "LGPL-3.0.txt"
    assert built["license"] == tmp_path / "LICENSE"
    assert built["notices"] == tmp_path / "THIRD_PARTY_NOTICES.txt"
    assert built["offer"] == tmp_path / "SOURCE_OFFER.md"


def test_guide_opens_locally_and_follows_links(qtbot: QtBot) -> None:
    guide = GuideWindow()
    qtbot.addWidget(guide)
    assert guide.page() == guide_dir() / "README.md"
    assert "FDCAD User Guide" in guide.browser.toPlainText()
    target = guide_dir() / "getting-started.md"
    cursor = guide.browser.document().find(
        "Getting started", 0, QTextDocument.FindFlag.FindCaseSensitively
    )
    link = cursor.charFormat().anchorHref()
    assert link == target.name
    guide.browser.setSource(guide.browser.source().resolved(QUrl(link)))
    assert guide.page() == target
    page = guide.browser.toPlainText()
    assert "book icon" in page.split("Help menu")[-1]
    sample = next(line for line in page.splitlines() if "Open Sample" in line)
    assert "Save As" in sample
    assert guide.back.isEnabled()
    guide.back.click()
    assert guide.page() == guide.index
    guide.forward.click()
    assert guide.page() == target
    guide.home_button.click()
    assert guide.page() == guide_dir() / "README.md"


@pytest.mark.parametrize(
    ("page", "link"),
    [
        ("sketching.md", "#tool-values-in-the-sketch"),
        ("typing-values.md", "sketching.md#typing-sizes-while-you-draw"),
    ],
)
def test_guide_links_to_a_heading_scroll_to_it(qtbot: QtBot, page: str, link: str) -> None:
    """Bug hunt F12: links to a heading ("page.md#heading") opened the top of the page."""
    guide = GuideWindow()
    qtbot.addWidget(guide)
    guide.resize(600, 300)
    guide.show()
    guide.browser.setSource(QUrl.fromLocalFile(str(guide_dir() / page)))
    qtbot.wait(10)
    guide.browser.setSource(guide.browser.source().resolved(QUrl(link)))
    qtbot.wait(10)
    assert guide.page() == guide_dir() / (link.split("#")[0] or page)
    assert guide.browser.verticalScrollBar().value() > 0


def test_guide_never_opens_web_pages(qtbot: QtBot) -> None:
    guide = GuideWindow()
    qtbot.addWidget(guide)
    before = guide.page()
    guide.browser.setSource(QUrl("https://example.org/page"))
    assert guide.page() == before
    assert guide.browser.blocked == "https://example.org/page"


def test_guide_says_when_it_is_missing(qtbot: QtBot, tmp_path: Path) -> None:
    guide = GuideWindow(folder=tmp_path)
    qtbot.addWidget(guide)
    assert guide.browser.toPlainText() == text.GUIDE_MISSING


def test_shortcuts_list_every_command_with_current_keys(qtbot: QtBot) -> None:
    keys = ShortcutMap({"file.new": ["Ctrl+Alt+N"]})
    rows = shortcut_rows(keys)
    assert len(rows) == len(COMMANDS)
    assert ("New Part", "File", "Ctrl+Alt+N") in rows
    dialog = ShortcutsDialog(keys)
    qtbot.addWidget(dialog)
    assert dialog.visible_rows() == len(COMMANDS)
    dialog.filter.setText("new part")
    assert dialog.visible_rows() >= 1
    dialog.filter.setText("Ctrl+Alt+N")
    assert dialog.visible_rows() == 1


def test_spec_bundles_the_user_guide_and_licenses() -> None:
    spec = (ROOT / "packaging" / "fdcad.spec").read_text(encoding="utf-8")
    assert "docs/user_guide" in spec
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.txt", "SOURCE_OFFER.md", "LGPL-2.1.txt"):
        assert name in spec


def test_help_text_has_no_dashes_or_protected_names() -> None:
    tree = ast.parse((ROOT / "src/fdcad/ui/strings_help.py").read_text(encoding="utf-8"))
    values = [
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]
    for value in values:
        assert chr(0x2013) not in value and chr(0x2014) not in value
        if value != text.NOT_AFFILIATED:  # the one sentence CLAUDE.md 7.5 allows
            assert re.search(r"SOLIDWORKS|Rhinoceros|Grasshopper", value) is None


def test_panel_help_tip_names_the_current_help_keys(window: MainWindow) -> None:
    """The panel's Help tooltip names the keys of Help for This Tool, as set now.

    F1 by default (Cmd+? on a Mac, D2896). A remapped key shows instead, and with no
    key the tooltip names none (D1002)."""
    from PySide6.QtGui import QKeySequence

    from fdcad.ui import strings_help

    panel = window.panel
    assert panel is not None
    native = QKeySequence.SequenceFormat.NativeText
    default = QKeySequence(window.commands.shortcuts.keys("help.tool")[0]).toString(native)
    assert default in panel.help_button.toolTip()
    window.settings.shortcut_overrides = {"help.tool": ["Ctrl+Shift+F1"]}
    window.commands.reload()
    window._show_panel_help_keys()
    remapped = QKeySequence("Ctrl+Shift+F1").toString(native)
    assert f"({remapped})" in panel.help_button.toolTip()
    window.settings.shortcut_overrides = {"help.tool": []}
    window.commands.reload()
    window._show_panel_help_keys()
    assert panel.help_button.toolTip() == strings_help.PANEL_HELP_TIP


def test_a_page_opened_in_a_shown_guide_has_its_text(qtbot: QtBot) -> None:
    """F1 on a tool showed the headings of the page with nothing under them."""
    guide = GuideWindow()
    qtbot.addWidget(guide)
    guide.show()
    qtbot.waitExposed(guide)
    page = guide.folder / "sketching.md"
    assert guide.show_topic(page, "Relations")
    document = guide.browser.document()
    layout = document.documentLayout()

    def missing() -> list[str]:
        out, block = [], document.begin()
        while block.isValid():
            drawn = layout.blockBoundingRect(block).height() > 5 and block.layout().lineCount() > 0
            if block.text().strip() and not drawn:
                out.append(block.text())
            block = block.next()
        return out

    # Qt lays out a long page in steps, so the last lines can come a moment later.
    qtbot.waitUntil(lambda: missing() == [], timeout=5000)
