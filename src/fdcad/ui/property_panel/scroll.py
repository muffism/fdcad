"""The scrolling part of a tool's panel (D2933).

A panel in the left panel is part of the window's own layout, so one that is taller
than the room makes the whole window taller, past the edge of the screen, and the
window cannot be made smaller while it is open. The rows of a long panel go in here,
under its header, so OK and Cancel stay in view.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt
from PySide6.QtGui import QMoveEvent, QResizeEvent
from PySide6.QtWidgets import QApplication, QFrame, QScrollArea, QStyle, QWidget


class SteadyScroll(QScrollArea):
    """A scroll area whose rows stay where they are on the screen when something above it,
    such as the box with what failed, comes or goes while the user types in one of them
    (D2965). The field being typed in went out of sight before."""

    def __init__(self) -> None:
        super().__init__()
        self._moved = 0

    def _field(self) -> QWidget | None:
        """The row widget with the keyboard focus, or None."""
        body, focus = self.widget(), QApplication.focusWidget()
        if body is None or focus is None or not body.isAncestorOf(focus):
            return None
        return focus

    def moveEvent(self, event: QMoveEvent) -> None:  # noqa: N802  (Qt override)
        """Note how far the area moved down or up. Its new size follows at once."""
        super().moveEvent(event)
        self._moved += event.pos().y() - event.oldPos().y()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802  (Qt override)
        """Scroll by as much as the area moved, as far as the field stays in view."""
        super().resizeEvent(event)
        moved, self._moved = self._moved, 0
        field = self._field()
        if not moved or field is None or event.oldSize().height() <= 0:
            return
        bar = self.verticalScrollBar()
        bar.setValue(bar.value() + moved)
        top = field.mapTo(self.viewport(), QPoint()).y()
        room = self.viewport().height() - field.height()
        if top < 0 or top > room:
            bar.setValue(bar.value() + (top if top < 0 else top - max(room, 0)))


class PanelScroll(QScrollArea):
    """Scrolls ``body`` up and down. It still asks for the width its rows need, so the
    fitting of narrow panels (``narrow.fit``, D2791) works on them as before."""

    def __init__(self, body: QWidget) -> None:
        super().__init__()
        self.setObjectName("panel_scroll")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        # Sideways only as a last resort, as in the feature panel (D2791).
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setWidget(body)

    def bar_width(self) -> int:
        """Room kept for the scroll bar, so rows do not move when it shows."""
        return self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent) + 2

    def minimumSizeHint(self) -> QSize:  # noqa: N802  (Qt override)
        """The width of the rows and a scroll bar, at a height of a few rows."""
        least = super().minimumSizeHint()
        body = self.widget()
        if body is None:
            return least
        return QSize(body.minimumSizeHint().width() + self.bar_width(), least.height())

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802  (Qt override)
        """Rows that change their width tell the layout around the scroll area."""
        if event.type() == QEvent.Type.LayoutRequest and watched is self.widget():
            self.updateGeometry()
        return super().eventFilter(watched, event)
