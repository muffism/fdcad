"""Where the small tool windows open, and how they close (D2973).

Measure, Mass Properties, Interference, Draft Analysis and the others are floating
windows. They open in the top right corner of the 3D view, not over the part, and stay
where the user moves them. Escape closes the one in front, and closing one any way
switches its button off, so the next click opens it again.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QWidget

if TYPE_CHECKING:
    from fdcad.ui.main_window.window import MainWindow

#: Window attribute of each tool with a ``panel``, and its command.
TOOLS = {
    "cavities": "evaluate.cavities",
    "change_test": "evaluate.change_test",
    "compare_bodies": "evaluate.compare_bodies",
    "curvature_colors": "evaluate.curvature_colors",
    "curvature_graph": "evaluate.curvature_graph",
    "draft_analysis": "evaluate.draft_analysis",
    "geometry_check": "evaluate.geometry_check",
    "interference": "evaluate.interference",
    "manufacturing": "evaluate.manufacturing",
    "mass_properties": "evaluate.mass_properties",
    "model_health": "evaluate.model_health",
    "print_estimate": "evaluate.print_estimate",
    "repair_references": "evaluate.repair_references",
    "undercut_analysis": "evaluate.undercut",
    "zebra": "evaluate.zebra",
}
_GAP = 12  # px between the tool window and the edge of the view
_STEP = 28  # px a second tool window is moved so the title of the first stays readable


def corner(view: QRect, size: QRect, taken: list[QPoint], screen: QRect) -> QPoint:
    """The place for a window of ``size``: the top right corner of ``view``, a step
    further for each window already there, and always inside ``screen``."""
    at = QPoint(view.right() - size.width() - _GAP, view.top() + _GAP)
    while any((at - other).manhattanLength() < _STEP for other in taken):
        at += QPoint(-_STEP, _STEP)
    x = max(screen.left(), min(at.x(), screen.right() - size.width()))
    y = max(screen.top(), min(at.y(), screen.bottom() - size.height()))
    return QPoint(x, y)


class ToolWindows(QObject):
    """Places the tool windows of the main window and closes them on Escape."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window)
        self.window = window
        self._commands: dict[QWidget, str] = {}
        self._placed: set[QWidget] = set()
        for name, command in TOOLS.items():
            self.adopt(getattr(window, name).panel, command)

    def adopt(self, panel: QWidget, command: str = "") -> None:
        """Look after ``panel``; ``command`` is the button that shows it."""
        self._commands[panel] = command
        panel.installEventFilter(self)
        panel.destroyed.connect(lambda _o=None, p=panel: self._forget(p))

    def _forget(self, panel: QWidget) -> None:
        self._commands.pop(panel, None)
        self._placed.discard(panel)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt name)
        """Place a tool window when it is first shown, and close it on Escape."""
        if not isinstance(watched, QWidget) or watched not in self._commands:
            return False
        kind = event.type()
        if kind == QEvent.Type.Show and watched not in self._placed:
            self._placed.add(watched)
            self._place(watched)
        elif kind == QEvent.Type.Close:
            action = self.window.commands.actions.get(self._commands[watched])
            if action is not None and action.isCheckable() and action.isChecked():
                action.trigger()  # its colours go too, and the next click opens it again
        elif (
            kind == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
        ):
            watched.close()
            return True
        return False

    def _place(self, panel: QWidget) -> None:
        tab = self.window.current
        if tab is None:
            return
        view = QRect(tab.mapToGlobal(QPoint(0, 0)), tab.size())
        viewport = tab.viewport
        if isinstance(viewport, QWidget):
            view = QRect(viewport.mapToGlobal(QPoint(0, 0)), viewport.size())
        taken = [p.pos() for p in self._commands if p is not panel and p.isVisible()]
        screen = self.window.screen().availableGeometry()
        panel.move(corner(view, QRect(QPoint(0, 0), panel.frameSize()), taken, screen))
