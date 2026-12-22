"""The Insert menu fits on a screen and leaves nothing out (D2974)."""

from __future__ import annotations

from itertools import pairwise

from PySide6.QtWidgets import QMenu

from fdcad.ui import strings
from fdcad.ui.body_tools.flow import COMMAND_TYPES
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.sheet_metal.flow import COMMANDS
from tests.ui.test_workflow import _folders, window  # noqa: F401  (fixtures)


def _insert(window: MainWindow) -> QMenu:  # noqa: F811
    boss = window.commands.actions["feature.extrude"]
    return next(m for m in window.menuBar().findChildren(QMenu) if boss in m.actions())


def test_the_menu_is_short_and_holds_every_command_once(
    window: MainWindow,  # noqa: F811
) -> None:
    """It was one list of 115 commands in two columns, 1046 px tall."""
    menu = _insert(window)
    listed = list(menu.actions())
    assert len(listed) <= 34  # with 28 px a row it fits on a 1050 line screen
    for action in menu.actions():
        sub = action.menu()
        if sub is not None:
            assert isinstance(sub, QMenu) and 2 <= len(sub.actions()) <= 32
            listed += sub.actions()
    ids = [id(a) for a in listed]
    assert len(ids) == len(set(ids))
    for cid in (*COMMAND_TYPES, *COMMANDS, "feature.import_step", "feature.split_for_print"):
        assert id(window.commands.actions[cid]) in ids, cid


def test_the_submenus_have_the_names_of_the_command_tabs(
    window: MainWindow,  # noqa: F811
) -> None:
    titles = [a.text() for a in _insert(window).actions() if a.menu() is not None]
    assert {strings.TAB_BODIES, strings.TAB_PRINT, "Sheet Metal", "Curves"} <= set(titles)
    separators = [a.isSeparator() for a in _insert(window).actions()]
    assert not separators[0] and not separators[-1]
    assert not any(a and b for a, b in pairwise(separators))
