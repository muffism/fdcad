"""The scrolling part of a tool's panel (D2933).

A panel in the left panel is part of the window's own layout, so one that is taller
than the room makes the whole window taller, past the edge of the screen, and the
window cannot be made smaller while it is open. The rows of a long panel go in here,
under its header, so OK and Cancel stay in view.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QStyle, QWidget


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
