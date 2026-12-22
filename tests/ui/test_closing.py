"""Closing a part, or FDCAD, while a rebuild is inside a long kernel call (D2984)."""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.cache import disk
from fdcad.core.document.model import Param
from fdcad.core.io import fdef
from fdcad.core.rebuild.engine import RebuildEngine, RebuildReport
from fdcad.ui import closing, strings
from fdcad.ui.commands.document import SetParam
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.session import DocumentSession
from tests.ui.sweep_support import close_window, idle, install_dialogs, make_window, open_part

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "samples" / "bracket.fdprt"


class _Long:
    """A rebuild that does not hear a cancel until ``let_end`` is set, as in one long
    kernel call."""

    def __init__(self, patch: pytest.MonkeyPatch) -> None:
        self.began, self.let_end = threading.Event(), threading.Event()
        self.real = RebuildEngine.rebuild

        def rebuild(engine: RebuildEngine, doc: object, **_how: object) -> RebuildReport:
            if engine.on_build is not None:
                engine.on_build(doc.features[-1])  # type: ignore[attr-defined]
            self.began.set()
            self.let_end.wait(60)
            return RebuildReport(results={}, cancelled=True)

        patch.setattr(RebuildEngine, "rebuild", rebuild)


@pytest.fixture
def window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, qtbot: QtBot) -> Iterator[MainWindow]:
    install_dialogs(monkeypatch)
    win = make_window(tmp_path)
    yield win
    close_window(win)


def test_a_part_closed_in_a_long_rebuild_keeps_what_the_rebuild_uses(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, qtbot: QtBot
) -> None:
    """It leaves the window at once; its crash note and cache go when the rebuild ends."""
    tab = open_part(window, SAMPLE)
    assert idle(tab)
    session = tab.session
    long = _Long(monkeypatch)
    try:
        session.request_rebuild()
        assert long.began.wait(20)
        note = session.journal.path
        assert note is not None and note.exists()
        cached = len(session.engine.cache)
        assert cached > 0
        count = window.tabs.count()
        start = time.monotonic()
        assert window.close_tab(window.tabs.indexOf(tab), ask=False)
        assert time.monotonic() - start < 5.0  # it waited 10 s, with the window frozen
        assert window.tabs.count() == count - 1
        assert not window.feedback.running("rebuild")
        assert window.status.text() == strings.READY  # not the step it was at
        assert closing.left() == 1
        assert note.exists() and len(session.engine.cache) == cached
    finally:
        long.let_end.set()
    qtbot.waitUntil(lambda: closing.left() == 0, timeout=20000)
    assert not note.exists() and len(session.engine.cache) == 0


def test_a_part_opened_again_keeps_its_own_files(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch, qtbot: QtBot, tmp_path: Path
) -> None:
    """The same file is opened, changed and saved while the closed part still waits for
    its rebuild. When the old part is freed, the new one keeps its crash note, its
    autosave and what is in the shape cache."""
    path = tmp_path / "part.fdprt"
    path.write_bytes(SAMPLE.read_bytes())

    def opened() -> DocumentTab:
        window.open_path(path)
        tab = window.current
        assert tab is not None and tab.session.path == path
        return tab

    old = opened()
    assert idle(old)
    old.session.wait_cache(30.0)
    long = _Long(monkeypatch)
    try:
        old.session.request_rebuild()
        assert long.began.wait(20)
        old_note = old.session.journal.path
        assert window.close_tab(window.tabs.indexOf(old), ask=False)
        assert closing.left() == 1
        monkeypatch.setattr(RebuildEngine, "rebuild", long.real)  # the new part's is real
        new = opened()
        assert new is not old
        # The kernel does one job at a time, so its rebuild waits; the window does not.
        extrude = next(f for f in new.session.document.features if f.type == "extrude")
        value = extrude.params["depth"].value + 1  # type: ignore[union-attr]
        change = SetParam(new.session, extrude.id, "depth", Param(f"{value}", value))
        start = time.monotonic()
        new.session.undo.push(change)
        new.session.save(tmp_path / "other.fdprt")
        new.session.save(path)  # over the file the closed part came from
        assert time.monotonic() - start < 5.0
        assert fdef.load(path).feature(extrude.id).params["depth"].value == value  # type: ignore[union-attr]
        new.session.undo.undo()
        window.autosave()
        new.autosaver.join()
        assert closing.left() == 1 and new.session.is_rebuilding
    finally:
        long.let_end.set()
    qtbot.waitUntil(lambda: closing.left() == 0, timeout=20000)
    assert idle(new)
    assert old_note is not None and not old_note.exists()
    note = new.session.journal.path
    assert note is not None and note.exists() and note != old_note
    assert new.autosaver.fdef_path.exists() and new.autosaver.lock.isLocked()
    assert new.session.report is not None and new.session.report.body is not None
    assert new.session.report.failed_at is None
    new.session.undo.redo()  # as the file has it: this is what gets stored
    assert idle(new)
    new.session.wait_cache(30.0)
    assert disk.load(disk.document_key(new.session.document)) is not None


def test_a_closed_part_never_rebuilds_again(qtbot: QtBot) -> None:
    """A helper that was lost asked for a held rebuild, also of a part that was closed."""
    session = DocumentSession.open(SAMPLE)
    session.close()
    session._lost("f5", "Base", session._generation)
    session._finished(RebuildReport(results={}, cancelled=True), session._generation)
    session.request_rebuild(force=True)
    assert not session.is_rebuilding and not session.is_working


def test_closing_a_part_does_not_wait_for_another_part(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    quiet = open_part(window, SAMPLE)
    assert idle(quiet)
    busy = open_part(window, ROOT / "samples" / "enclosure.fdprt")
    assert idle(busy)
    long = _Long(monkeypatch)
    try:
        busy.session.request_rebuild()
        assert long.began.wait(20)
        start = time.monotonic()
        assert window.close_tab(window.tabs.indexOf(quiet), ask=False)
        assert time.monotonic() - start < 5.0
        assert closing.left() == 0 and busy.session.is_rebuilding
    finally:
        long.let_end.set()


_APP = """
import os, sys, time
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from fdcad.core.rebuild.engine import RebuildEngine, RebuildReport
import fdcad.app
from fdcad import portable
from fdcad.ui import closing, system_integration

# Never the preferences of this computer's user, and never their open FDCAD: a start
# with a part hands it to the FDCAD that runs already.
portable._ACTIVE = Path(sys.argv[1])
portable.enable = lambda *_a, **_k: portable._ACTIVE
system_integration.hand_off = lambda *_a, **_k: False
system_integration.InstanceServer.listen = lambda _self: False

ended = []
def slow(engine, doc, **_how):
    if engine.on_build is not None:
        engine.on_build(doc.features[-1])
    began.append(1)
    time.sleep(3)
    ended.append(len(list(Path(sys.argv[1]).rglob("Journal/*.json"))))
    return RebuildReport(results={}, cancelled=True)

began = []
RebuildEngine.rebuild = slow

def close():
    if not began:
        QTimer.singleShot(50, close)
        return
    window = next(w for w in QApplication.topLevelWidgets() if type(w).__name__ == "MainWindow")
    window.close()
    QTimer.singleShot(0, lambda: QApplication.exit(19))

run_loop = QApplication.exec

def exec_and_close(*_a):
    QTimer.singleShot(500, close)  # a timer needs the application to be there
    return run_loop()

QApplication.exec = exec_and_close
code = fdcad.app.main(["fdcad", sys.argv[2]])
assert ended == [1], ended  # the note was there until the rebuild ended
assert closing.left() == 0 and not QApplication.topLevelWidgets()
assert not list(Path(sys.argv[1]).rglob("Journal/*.json"))
print("closed", code)
"""


def test_fdcad_can_close_in_a_long_rebuild(tmp_path: Path) -> None:
    """The whole app in a process of its own: it waits for the rebuild, deletes every
    window, removes the note of the part and keeps the exit code."""
    import os

    env = os.environ | {
        "FDCAD_DATA_DIR": str(tmp_path),
        "FDCAD_CACHE_DIR": str(tmp_path / "Cache"),
        "FDCAD_REBUILD_HELPER": "0",
    }
    run = subprocess.run(
        [sys.executable, "-c", _APP, str(tmp_path), str(SAMPLE)],
        capture_output=True,
        text=True,
        timeout=180,
        cwd=ROOT,
        env=env,
    )
    assert run.returncode == 0, run.stderr[-3000:]
    assert "closed" in run.stdout
