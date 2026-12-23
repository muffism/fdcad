"""A background job lives until its result has arrived, and no longer (D2989)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import weakref
from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import QLabel
from pytestqt.qtbot import QtBot

from fdcad.ui import background

ROOT = Path(__file__).resolve().parents[2]


class _Signals(QObject):
    done = Signal(str)


class _Job(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.signals = _Signals()

    def run(self) -> None:
        self.signals.done.emit("written")


class _Label(QLabel):
    """Its ``setText`` is overridden in Python, as that of the status line."""

    def setText(self, text: str) -> None:  # noqa: N802
        super().setText(text)


@pytest.mark.parametrize("kind", ["overridden", "lambda"])
def test_a_job_nobody_keeps_tells_its_result(qtbot: QtBot, kind: str) -> None:
    """The pool's thread deleted the job before the UI thread had its message."""
    label = _Label("")
    qtbot.addWidget(label)
    freed: list[str] = []
    pool = QThreadPool.globalInstance()
    slot: Callable[[str], None] = (
        label.setText if kind == "overridden" else lambda text: label.setText(text)
    )
    for number in range(20):
        label.setText("")
        job = _Job()
        weakref.finalize(job.signals, lambda: freed.append(threading.current_thread().name))
        job.signals.done.connect(slot)
        background.start_job(pool, job)
        del job
        assert pool.waitForDone(20000)  # it has ended before the UI thread looks
        assert len(freed) == number
        qtbot.waitUntil(lambda n=number: len(freed) == n + 1, timeout=20000)
        assert label.text() == "written"
    assert set(freed) == {threading.main_thread().name}
    assert not background._running


_MANY = """
import sys
from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal
from PySide6.QtWidgets import QApplication
from fdcad.ui.background import start_job
app, got, made, many = QApplication([]), [], [0], 6000
class Signals(QObject):
    done = Signal(str)
class Job(QRunnable):
    def __init__(self):
        super().__init__()
        self.signals = Signals()
    def run(self):
        self.signals.done.emit("x")
def more():
    for _ in range(4 if made[0] < many else 0):
        made[0] += 1
        job = Job()
        job.signals.done.connect(lambda text: got.append(text))
        start_job(QThreadPool.globalInstance(), job)
    if len(got) == many:
        app.quit()
timer = QTimer()
timer.timeout.connect(more)
timer.start(0)
QTimer.singleShot(60000, app.quit)
app.exec()
sys.exit(0 if len(got) == many else 3)
"""


def test_thousands_of_jobs_end_without_a_crash() -> None:
    """With ``pool.start(job)`` this ended with an access violation in every run."""
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), QT_QPA_PLATFORM="offscreen")
    ran = subprocess.run([sys.executable, "-c", _MANY], env=env, capture_output=True, timeout=120)
    assert ran.returncode == 0, ran.stderr.decode(errors="replace")[-2000:]


def test_every_job_is_started_in_one_place() -> None:
    found = [
        f"{path.relative_to(ROOT)}:{number}"
        for path in sorted((ROOT / "src" / "fdcad").rglob("*.py"))
        if path.name != "background.py"
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"(globalInstance\(\)|\b_?pool)\.(start|tryStart)\(", line)
    ]
    assert found == [], "use fdcad.ui.background.start_job"
