"""Start background jobs so they live as long as needed, and no longer (D633, D2989)."""

from __future__ import annotations

import itertools

from PySide6.QtCore import QCoreApplication, QObject, QRunnable, QThreadPool, Signal, Slot
from shiboken6 import isValid

#: The jobs that run, or whose results are still on their way to the UI thread.
_running: dict[int, QRunnable] = {}
_numbers = itertools.count()


class _Keeper(QObject):
    """Lets a job go on the UI thread, after everything the job sent has arrived."""

    ended = Signal(int)

    def __init__(self, app: QCoreApplication) -> None:
        super().__init__(app)
        self.ended.connect(self.let_go)

    @Slot(int)
    def let_go(self, number: int) -> None:
        """Forget job ``number``. Python frees it here unless its caller kept it."""
        _running.pop(number, None)


_keeper: _Keeper | None = None


def start_job(pool: QThreadPool, job: QRunnable) -> None:
    """Run ``job`` on ``pool``. Call it on the UI thread, for every job.

    ``pool.start(job)`` is not enough. With auto delete on, the pool's thread deletes
    the job and its ``signals`` as soon as ``run`` returns. PySide delivers a result to
    the ``signals`` object itself when the slot is a lambda or is overridden in Python,
    so the result was lost, or the object was deleted twice and FDCAD closed (D2989).
    With auto delete off, Python never frees the job (D633).

    Here the job is kept until its results have arrived. The note that it has ended
    goes the same way as they do, after them.
    """
    global _keeper
    app = QCoreApplication.instance()
    if app is not None and (_keeper is None or not isValid(_keeper)):
        _keeper = _Keeper(app)
    keeper, number = _keeper, next(_numbers)
    _running[number] = job

    def run() -> None:
        try:
            _running[number].run()  # this thread holds no name for the job
        finally:
            if keeper is not None and isValid(keeper):
                keeper.ended.emit(number)

    pool.start(run)


def forget_all() -> None:
    """Let every job go when FDCAD closes. No job may run any more."""
    _running.clear()
