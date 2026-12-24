"""Where the context toolbar and the right click menu go on the screen, so that neither
covers the other and both can be read (T8.3, D3043)."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize

#: Between the cursor and the bar, and between the bar and the menu.
CURSOR_PX = 16
GAP_PX = 2


def beside_cursor(cursor: QPoint, size: QSize, screen: QRect) -> QPoint:
    """Top left of a bar of ``size`` below and right of the cursor, or on its other side
    where the screen ends."""
    x, y = cursor.x() + CURSOR_PX, cursor.y() + CURSOR_PX
    if x + size.width() > screen.right() + 1:
        x = cursor.x() - CURSOR_PX - size.width()
    if y + size.height() > screen.bottom() + 1:
        y = cursor.y() - CURSOR_PX - size.height()
    return QPoint(max(screen.left(), x), max(screen.top(), y))


def by_bar(bar: QRect, size: QSize, screen: QRect) -> QPoint | None:
    """Top left of a menu of ``size`` that does not touch ``bar``: just below it, or where
    the screen has no room for that, beside it, or above it. None when nothing fits."""
    right, bottom = screen.right() + 1, screen.bottom() + 1
    if size.width() > screen.width() or size.height() > screen.height():
        return None
    x = max(screen.left(), min(bar.left(), right - size.width()))
    y = max(screen.top(), min(bar.top(), bottom - size.height()))
    below = bar.bottom() + 1 + GAP_PX
    if below + size.height() <= bottom:
        return QPoint(x, below)
    if bar.right() + 1 + GAP_PX + size.width() <= right:
        return QPoint(bar.right() + 1 + GAP_PX, y)
    if bar.left() - GAP_PX - size.width() >= screen.left():
        return QPoint(bar.left() - GAP_PX - size.width(), y)
    above = bar.top() - GAP_PX - size.height()
    return QPoint(x, above) if above >= screen.top() else None
