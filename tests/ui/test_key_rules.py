"""Default keys follow the Windows rules (TR380 item 5, D1003)."""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication

from fdcad.ui import strings
from fdcad.ui.input.commands import COMMANDS, ShortcutMap, normalize
from fdcad.ui.input.key_rules import menu_letters, windows_problems

_MENUS = [
    strings.MENU_FILE,
    strings.MENU_EDIT,
    strings.MENU_VIEW,
    strings.MENU_INSERT,
    strings.MENU_TOOLS,
    strings.MENU_HELP,
]


def _defaults(mac: bool) -> dict[str, list[str]]:
    shortcuts = ShortcutMap({}, mac=mac)
    return {c.id: list(shortcuts.keys(c.id)) for c in COMMANDS}


def test_the_rules_catch_each_case() -> None:
    letters = menu_letters(["&File", "&Edit", "Save && Close"])
    assert letters == {"F", "E"}
    found = windows_problems(
        {"a": ["Ctrl+Alt+S"], "b": ["Meta+D"], "c": ["Alt+F"], "d": ["Ctrl+S"], "e": ["Ctrl+S"]},
        letters,
    )
    assert len(found) == 4
    assert windows_problems({"a": ["Alt+C", "Ctrl+Shift+S"]}, letters) == []


def test_default_keys_break_no_windows_rule() -> None:
    assert windows_problems(_defaults(mac=False), menu_letters(_MENUS)) == []


def test_quit_and_force_rebuild_never_share_a_key(qapp: QApplication) -> None:
    quit_keys = {k.toString() for k in QKeySequence.keyBindings(QKeySequence.StandardKey.Quit)}
    for mac in (False, True):
        rebuild = set(ShortcutMap({}, mac=mac).keys("edit.force_rebuild"))
        assert not rebuild & quit_keys


#: Keys that are not commands: Qt or one widget handles them where they work.
_ELSEWHERE = {"escape", "ctrl+k"}


def _file_keys() -> set[str]:
    """The Windows keys that SHORTCUTS.md lists in sections 2 to 6."""
    text = (Path(__file__).parents[2] / "SHORTCUTS.md").read_text(encoding="utf-8")
    text = text.split("## 2. ")[1].split("## 7. ")[0]
    navigation = text.index("### Viewport navigation")
    text = text[:navigation] + text[text.index("## 4. ") :]
    text = text.replace("### Node editor", "").replace("Ctrl+1 to Ctrl+7", ", ".join(
        f"Ctrl+{i}" for i in range(1, 8)
    ))  # fmt: skip
    keys: set[str] = set()
    for line in re.findall(r"^\d+a?\. (.*)$", text, re.MULTILINE):
        listed = re.sub(r"\(.*?\)", "", line).partition(": ")[2]
        for word in re.split(r", or the |, or |, and the |, | or ", listed.split(". ")[0]):
            key = word.strip().replace("Page Down", "PgDown").replace("Page Up", "PgUp")
            key = key.replace("comma", ",").replace("Menu key", "Menu").replace("Enter", "Return")
            if re.fullmatch(r"(?:(?:Ctrl|Shift|Alt)\+)*(?:[A-Z0-9,]|F\d+|[A-Z][A-Za-z]+)", key):
                keys.add(normalize(key))
    return keys


def test_shortcuts_file_lists_the_keys_that_work_and_no_other() -> None:
    """D13: the default keys come from SHORTCUTS.md. Eight keys in it did nothing, and
    five belonged to commands that do not exist (D3045)."""
    bound = {normalize(k) for keys in _defaults(mac=False).values() for k in keys}
    listed = _file_keys()
    assert listed - bound - _ELSEWHERE == set(), "listed, but nothing happens"
    assert bound - listed == set(), "works, but is not listed"
