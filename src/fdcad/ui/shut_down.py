"""Take the app's widgets down in order before Python shuts down (D2982).

When the event loop ends, PySide deletes the Python objects that are left in the
order of their addresses, while they still hold each other. One widget could be
deleted a second time from inside its own deletion, and the process then ended
with a crash after the window had closed (exit code 127 on Windows, an abort on
the Mac). ``shut_down`` has Qt delete every window from the top, as closing one in
use does, and frees Python's side while the application object still exists.
"""

from __future__ import annotations

import gc

from PySide6.QtCore import QEvent, QThreadPool
from PySide6.QtWidgets import QApplication

from fdcad.ui.background import forget_all
from fdcad.ui.closing import finish_all

#: Deleting a window can free one that a Python object kept: look again this often.
ROUNDS = 5


def shut_down(app: QApplication) -> int:
    """Delete every window that is left. Call it once the event loop has ended.

    Returns how many top level widgets are still there, which is 0 unless one is
    made again while the others go.
    """
    QThreadPool.globalInstance().waitForDone()  # a job may still use what goes now
    forget_all()  # nobody hears their results any more (D2989)
    finish_all()  # the parts that were closed while they were rebuilding (D2984)
    for _ in range(ROUNDS):
        windows = [w for w in app.topLevelWidgets() if w.parent() is None]
        for window in windows:
            window.deleteLater()
        del windows
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        gc.collect()
        if not app.topLevelWidgets():
            return 0
    return len(app.topLevelWidgets())
