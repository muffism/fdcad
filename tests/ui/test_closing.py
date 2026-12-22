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

from fdcad.core.rebuild.engine import RebuildEngine, RebuildReport
from fdcad.ui import closing, strings
from fdcad.ui.main_window.window import MainWindow
from tests.ui.sweep_support import close_window, idle, install_dialogs, make_window, open_part

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "samples" / "bracket.fdprt"


class _Long:
    """A rebuild that does not hear a cancel until ``let_end`` is set, as in one long
    kernel call."""

    def __init__(self, patch: pytest.MonkeyPatch) -> None:
        self.began, self.let_end = threading.Event(), threading.Event()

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
