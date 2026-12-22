"""Parts that were closed while their rebuild was inside a long kernel call (D2984).

A rebuild stops between two features, so a feature that takes 30 seconds keeps the
part's shapes, cache and crash note in use for that long after the part was closed.
The window waited for it, frozen, for at most 10 seconds, and then took everything
away while the rebuild still ran. Now the part leaves the window at once and is kept
here until its rebuild has ended. UI thread only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QCoreApplication, QTimer

if TYPE_CHECKING:
    from fdcad.ui.session import DocumentSession

#: How long closing a part waits for its rebuild before it leaves it to finish here.
CLOSE_WAIT_MS = 250
#: How often the parts that are left are looked at.
_LOOK_MS = 200

_waiting: list[DocumentSession] = []
_timer: QTimer | None = None


def release(session: DocumentSession) -> None:
    """Free what ``session`` holds now, or as soon as its background work has ended."""
    session.cancel_rebuild()
    session.wait_own(CLOSE_WAIT_MS)
    session.go_quiet()
    if not session.is_working:
        session.close()
        return
    _waiting.append(session)
    global _timer
    if _timer is None:
        _timer = QTimer(QCoreApplication.instance())
        _timer.setInterval(_LOOK_MS)
        _timer.timeout.connect(_look)
        _timer.destroyed.connect(_forget_timer)
    _timer.start()


def left() -> int:
    """How many closed parts still wait for their rebuild to end."""
    return len(_waiting)


def finish_all() -> None:
    """Free every part that is left. Call it when no background work runs any more."""
    while _waiting:
        _waiting.pop().close()


def _look() -> None:
    for session in [s for s in _waiting if not s.is_working]:
        _waiting.remove(session)
        session.close()
    if not _waiting and _timer is not None:
        _timer.stop()


def _forget_timer() -> None:
    global _timer
    _timer = None
