"""Crashes from widgets and layout items with two owners (IDEAS 84, 85, 88; D2980 to D2982)."""

from __future__ import annotations

import gc
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import shiboken6
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLayoutItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from pytestqt.qtbot import QtBot

from fdcad.ui import layout_items
from fdcad.ui.layout_items import item_at, let_go, reading, widget_at, widgets_in
from fdcad.ui.property_panel.columns import keep_aligned
from fdcad.ui.widget_owner import python_owned
from tests.ui.sweep_support import close_window, idle, install_dialogs, make_window, open_part

ROOT = Path(__file__).resolve().parents[2]

#: Panels whose rows were filled before they went into the layout, with a button that
#: knows its panel, as FDCAD's panels are. Python frees them at ``{how}``.
_PANELS = """
import gc, sys
from PySide6.QtWidgets import *
import fdcad.ui
gc.disable()
app = QApplication(["test", "-platform", "offscreen"])
def panel():
    root = QWidget()
    rows = QVBoxLayout(root)
    for _ in range(3):
        box, button, row = QWidget(), QPushButton("a"), QHBoxLayout()
        button.panel = root
        QHBoxLayout(box).addWidget(button)
        row.addWidget(box)
        rows.addLayout(row)
for _ in range(60):
    panel()
if sys.argv[1] == "collection":
    gc.collect()
print("done", flush=True)
"""

#: Layouts are read, their widgets go, and list rows are made and deleted where the
#: layout items were. Reading with ``layout.itemAt`` ends this with a crash in the
#: deferred delete of a list, as on the Mac (IDEAS 85).
_LISTS = """
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import *
from fdcad.ui.layout_items import widget_at
app = QApplication(["test", "-platform", "offscreen"])
def delete_now():
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
kept = []
for _ in range(40):
    root = QWidget()
    rows = QVBoxLayout(root)
    for _ in range(25):
        rows.addWidget(QWidget())
    for index in range(25):
        assert widget_at(rows, index) is not None
    for child in root.findChildren(QWidget):
        child.deleteLater()
    del child
    delete_now()
    kept.append(root)
for turn in range(60):
    items = QListWidget()
    for _ in range(60):
        items.addItem(QListWidgetItem("a"))
    if turn % 2:
        items.clear()
    items.deleteLater()
    del items
    delete_now()
print("done", flush=True)
"""


#: A list, tree or view asked what is at a point, not a layout asked for an item.
_POINT = re.compile(r"\.itemAt\((pos|event\.position\(\)\.toPoint\(\))\)")


def _run(code: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code, *args], capture_output=True, text=True, timeout=120, cwd=ROOT
    )


def _left_over() -> list[QLayoutItem]:
    """Python objects of layout items that Qt made and no one uses any more."""
    gc.collect()
    return [
        w
        for w in shiboken6.getAllValidWrappers()
        if isinstance(w, QLayoutItem)
        and not isinstance(w, QLayout)
        and not shiboken6.createdByPython(w)
    ]


@pytest.mark.parametrize("how", ["exit", "collection"])
def test_python_can_free_a_panel_without_a_crash(how: str) -> None:
    """At exit this ended with code 127 or 139 on Windows every time before D2981. A
    collection does so on some runs only; the test of who owns the controls is exact."""
    run = _run(_PANELS, how)
    assert run.returncode == 0, run.stderr[-2000:]
    assert "done" in run.stdout


def test_a_list_can_go_after_a_layout_was_read() -> None:
    """Python's debug allocator overwrites what is freed, so a use after it always shows."""
    run = subprocess.run(
        [sys.executable, "-c", _LISTS],
        capture_output=True,
        text=True,
        timeout=120,
        cwd=ROOT,
        env={**os.environ, "PYTHONMALLOC": "debug"},
    )
    assert run.returncode == 0, run.stderr[-2000:]
    assert "done" in run.stdout


@pytest.mark.parametrize("how", ["box", "insert", "grid", "form", "form word", "nested"])
def test_a_filled_row_gives_its_controls_to_the_panel(qtbot: QtBot, how: str) -> None:
    root = QWidget()
    qtbot.addWidget(root)
    row = QHBoxLayout()
    row.addWidget(QPushButton("a"))
    row.addWidget(QLabel("b"))
    if how == "box":
        QVBoxLayout(root).addLayout(row)
    elif how == "insert":
        QVBoxLayout(root).insertLayout(0, row)
    elif how == "grid":
        QGridLayout(root).addLayout(row, 0, 0)
    elif how == "form":
        QFormLayout(root).addRow(row)
    elif how == "form word":
        QFormLayout(root).addRow("Size", row)
    else:
        column = QVBoxLayout()
        column.addLayout(row)
        QVBoxLayout(root).addLayout(column)
    assert root.findChild(QPushButton) is not None
    assert python_owned(root) == []
    assert row.count() == 2  # they stay where they were


def test_reading_a_layout_leaves_nothing_behind(qtbot: QtBot) -> None:
    root = QWidget()
    qtbot.addWidget(root)
    rows = QVBoxLayout(root)
    labels = [QLabel(str(i)) for i in range(4)]
    for label in labels:
        rows.addWidget(label)
    rows.addSpacing(5)
    inside = QHBoxLayout()
    rows.addLayout(inside)
    before = len(_left_over())
    assert widgets_in(rows) == labels
    assert widget_at(rows, 1) is labels[1]
    assert widget_at(rows, 4) is None and widget_at(rows, 99) is None
    with reading():
        with reading():
            first = item_at(rows, 0)
        assert first is not None and first.widget() is labels[0]  # the outer block still reads
        assert item_at(rows, 5) is inside
        let_go([first])
        assert not shiboken6.isValid(first)
    del first
    assert len(_left_over()) == before
    assert shiboken6.isValid(inside) and rows.count() == 6
    assert [label.parentWidget() for label in labels] == [root] * 4
    with pytest.raises(RuntimeError):
        item_at(rows, 0)


def test_reading_a_layout_again_and_again_keeps_no_objects(qtbot: QtBot) -> None:
    root = QWidget()
    qtbot.addWidget(root)
    rows = QVBoxLayout(root)
    rows.addWidget(QLabel("a"))
    widget_at(rows, 0)
    gc.collect()
    before = sys.getallocatedblocks()
    for _ in range(2000):
        widget_at(rows, 0)
    assert sys.getallocatedblocks() - before < 200


def test_the_window_and_its_panels_leave_no_layout_items_behind(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The panels read their layouts to line rows up and to fit the left panel."""
    install_dialogs(monkeypatch)
    before = len(_left_over())
    win = make_window(tmp_path)
    tab = open_part(win, ROOT / "samples" / "bracket.fdprt")
    for command in ("feature.sweep", "feature.move_face", "feature.fillet", "view.section"):
        win.commands.actions[command].trigger()
        assert idle(tab)
        QApplication.processEvents()
        assert len(_left_over()) == before, command
        if win.panel is not None and win.panel.is_editing:
            win.panel.cancel()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        assert len(_left_over()) == before, command
    doubled = [w for w in win.findChildren(QWidget) if python_owned(w)]
    close_window(win)
    assert doubled == []


def test_lining_a_panel_up_lets_its_items_go_once(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One by one it took 15 ms for each time an Extrude panel lines its rows up, against
    4 ms for all at once."""
    install_dialogs(monkeypatch)
    win = make_window(tmp_path)
    tab = open_part(win, ROOT / "samples" / "bracket.fdprt")
    assert idle(tab)
    extrude = next(f for f in tab.session.document.features if f.type == "extrude")
    win.edit_feature(extrude.id)
    assert win.panel is not None and win.panel.is_editing
    calls: list[int] = []
    let_go_now = layout_items.let_go
    monkeypatch.setattr(
        layout_items, "let_go", lambda items: (calls.append(len(items)), let_go_now(items))
    )
    keep_aligned(win.panel)
    win.panel.cancel()
    close_window(win)
    assert calls[0] > 20 and len(calls) == 1


def test_no_module_reads_layout_items_itself() -> None:
    """``QLayout.itemAt``, ``takeAt`` and the like are called in ``layout_items`` only. A
    list's or a tree's own ``itemAt`` takes a point, and its items tell PySide."""
    found = []
    for path in sorted((ROOT / "src" / "fdcad" / "ui").rglob("*.py")):
        if path.name == "layout_items.py":
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if any(call in line for call in (".takeAt(", ".takeRow(", ".itemAtPosition(")) or (
                ".itemAt(" in line and not _POINT.search(line)
            ):
                found.append(f"{path.name}:{number}: {line.strip()}")
    assert found == []


def test_shut_down_deletes_every_window_in_order(tmp_path: Path) -> None:
    """In a process of its own: it deletes every window there is."""
    code = (
        "import sys, gc\n"
        "from PySide6.QtWidgets import QApplication, QDialog, QPushButton, QVBoxLayout\n"
        "from fdcad.ui.shut_down import shut_down\n"
        "app = QApplication(['test', '-platform', 'offscreen'])\n"
        "gone = []\n"
        "kept = QDialog()\n"
        "child = QDialog(kept)\n"
        "button = QPushButton('a'); QVBoxLayout(kept).addWidget(button); button.owner = kept\n"
        "for name, w in (('kept', kept), ('child', child), ('button', button)):\n"
        "    w.destroyed.connect(lambda *_a, n=name: gone.append(n))\n"
        "del w\n"
        "kept.show(); child.show()\n"
        "assert shut_down(app) == 0\n"
        "assert sorted(gone) == ['button', 'child', 'kept'], gone\n"
        "assert app.topLevelWidgets() == []\n"
        "print('done')\n"
    )
    run = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=120, cwd=ROOT
    )
    assert run.returncode == 0 and "done" in run.stdout, run.stderr[-2000:]


_TAKES = """
import gc, sys
from PySide6.QtWidgets import *
from fdcad.sysinfo import private_memory, process_memory
from fdcad.ui.layout_items import take_form_widgets, take_widgets

app = QApplication(["test", "-platform", "offscreen"])
root, other = QWidget(), QWidget()
row, form = QHBoxLayout(root), QFormLayout(other)
label = QLabel("a", root)
name, field = QLabel("n", other), QLabel("f", other)

def turns(count):
    for _ in range(count):
        row.addWidget(label)
        assert take_widgets(row) == [label]
        form.addRow(name, field)
        assert take_form_widgets(form) == [name, field]
    gc.collect()
    return private_memory() or process_memory()

start = turns(20000)
grown = turns(150000) - start
assert label.parentWidget() is root and name.text() == "n"
print("grown", grown)
"""


def test_emptying_a_layout_again_and_again_keeps_no_memory(tmp_path: Path) -> None:
    """The items ``takeAt`` gives were never deleted: 450,000 of them took 43 MB."""
    run = _run(_TAKES)
    assert run.returncode == 0, run.stderr[-2000:]
    assert int(run.stdout.split("grown")[1]) < 8 * 2**20
