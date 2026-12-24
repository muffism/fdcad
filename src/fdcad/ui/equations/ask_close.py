"""Ask before a window with typed rows closes without its buttons.

Esc also ends a cell, so one press too many closed the window and dropped every
new row. Cancel itself never asks.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QKeyEvent
from PySide6.QtWidgets import QDialog, QMessageBox


class AskBeforeClosing(QDialog):
    """A dialog whose Esc and close button ask first while ``has_changes`` is True."""

    discard_title = ""
    discard_question = ""

    def has_changes(self) -> bool:
        """True when closing now would lose something."""
        return False

    def _may_close(self) -> bool:
        if not self.isVisible() or not self.has_changes():
            return True
        answer = QMessageBox.question(
            self,
            self.discard_title,
            self.discard_question,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        """Esc closes the window, asking first when there are changes."""
        if event.key() == Qt.Key.Key_Escape and not self._may_close():
            event.accept()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        """The window's own close button asks as Esc does."""
        if not self._may_close():
            event.ignore()
            return
        super().closeEvent(event)
