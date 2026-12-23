"""Status bar widgets: sketch status and the unit selector (PHASE1_CORRECTIONS L6)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QFont, QMouseEvent, QResizeEvent
from PySide6.QtWidgets import QLabel, QMenu, QSizePolicy, QStatusBar, QToolButton, QWidget

from fdcad.core.units import UnitSystem
from fdcad.ui import strings
from fdcad.ui.themes import theme
from fdcad.ui.themes.typography import tabular


def sketch_state(text: str) -> str | None:
    """The state of a sketch status text: under, full, over, or None."""
    for state, template in strings.SKETCH_STATUS.items():
        prefix = template.split("{", 1)[0]
        if prefix and text.startswith(prefix):
            return state
    return None


#: The font feature of digits that all have one width.
_FIGURES = QFont.Tag("tnum")


class StillLabel(QLabel):
    """A status bar text that changes often and moves nothing else when it does (D2987).

    A new text makes a label ask its layout for room, and that request goes up to the
    window, which then lays everything out again and asks every button of the command
    tabs for its size. That took 5 ms for each mouse move over the view and for each
    step of a rebuild, and up to 0.25 s while the kernel held Python's lock. ``place``
    goes into the bar instead of the label. It has no layout, so the request ends there.
    """

    def __init__(self, text: str = "", fills: bool = False, figures: bool = False) -> None:
        super().__init__(text)
        self._figures = figures  # digits of one width, so numbers do not jump (U2.4)
        #: What to add to the status bar.
        self.place = _Place(self, fills)
        self._keep_figures()
        self.place.fit()  # the first text needs its room too

    def setText(self, text: str) -> None:  # noqa: N802  (Qt override)
        """Show ``text`` in the room there is, or in more when it needs more."""
        super().setText(text)
        self.place.fit()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802  (Qt override)
        """Another font or style needs another height."""
        super().changeEvent(event)
        place = getattr(self, "place", None)  # not there yet while Qt makes the label
        if place is not None and event.type() in (
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
        ):
            self._keep_figures()
            place.fit()

    def _keep_figures(self) -> None:
        """The style gives ``place`` a font, and Qt hands that down without the figures."""
        if self._figures and not self.font().featureValue(_FIGURES):
            self.setFont(tabular(self.font()))


class _Place(QWidget):
    """The room of a ``StillLabel``: all there is (``fills``), or what its text needs, not
    changed for a few letters less."""

    def __init__(self, label: StillLabel, fills: bool) -> None:
        super().__init__()
        self._label, self._fills = label, fills
        self._width = self._height = -1
        label.setParent(self)
        width = QSizePolicy.Policy.Ignored if fills else QSizePolicy.Policy.Fixed
        self.setSizePolicy(width, QSizePolicy.Policy.Fixed)

    def fit(self) -> None:
        """Take more room when the text needs it."""
        need = self._label.sizeHint()
        if need.height() != self._height:
            self._height = need.height()
            self.setFixedHeight(self._height)
        if self._fills:
            return
        width = need.width() if self._label.text() else 0
        spare = 8 * self._label.fontMetrics().averageCharWidth() if width else 0
        if not width <= self._width <= width + spare:
            self._width = width
            self.setFixedWidth(width)

    def resizeEvent(self, _event: QResizeEvent) -> None:  # noqa: N802  (Qt override)
        """The label has all of the room."""
        self._label.setGeometry(self.rect())


class MessageLabel(StillLabel):
    """What the last command did or needs. A new message takes away the description of
    the button under the cursor, which covers this label (D2970)."""

    def __init__(self, text: str, bar: QStatusBar) -> None:
        super().__init__(text, fills=True)
        self._bar = bar
        #: The description a button or menu entry shows now, "" when it shows none.
        self.tip = ""

    def setText(self, text: str) -> None:  # noqa: N802  (Qt override)
        """Show the message, also while the cursor rests on the button just clicked."""
        super().setText(text)
        if self.tip and text not in ("", strings.READY) and self._bar.currentMessage() == self.tip:
            self._bar.clearMessage()


class SketchStatusLabel(QLabel):
    """Under, fully or over defined, in the sketch colours (W3.4). Hidden when empty.
    A click opens the sketch problem list (TR38, D1301)."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sketch_status")
        self.state: str | None = None
        self.setToolTip(strings.PROBLEMS_TIP)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hide()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802  (Qt override)
        """A left click opens the problem list."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def setText(self, text: str) -> None:  # noqa: N802  (Qt override)
        """Show the text in the colour of its state."""
        super().setText(text)
        self.state = sketch_state(text)
        self.restyle()
        self.setVisible(bool(text))

    def restyle(self) -> None:
        """Pick the colour again, for example after the theme changed."""
        colors = theme.palette()
        color = {
            "under": colors.sketch_under,
            "full": colors.sketch_full,
            "over": colors.sketch_over,
            "empty": theme.chrome().muted,
            "dangling": colors.state_warning,  # TR38 (D1301)
            "invalid": colors.sketch_over,
            "no_solution": colors.sketch_over,
        }.get(self.state or "")
        sheet = f"QLabel {{ color: {color}; font-weight: 600; }}" if color else ""
        if sheet != self.styleSheet():  # Qt styles the label again even for the same sheet
            self.setStyleSheet(sheet)


class UnitSelector(QToolButton):
    """The part's display units at the bottom right. A click opens the list."""

    unit_chosen = Signal(object)  # UnitSystem

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("unit_selector")
        self.setMinimumHeight(24)  # the U3.3 hit area
        self.setAutoRaise(True)
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.setToolTip(strings.UNIT_SELECTOR_TIP)
        menu = QMenu(self)
        self.unit_actions = {}
        for unit in UnitSystem:
            action = menu.addAction(strings.UNIT_NAMES.get(unit.value, unit.value))
            action.setCheckable(True)
            action.triggered.connect(lambda _c=False, u=unit: self.unit_chosen.emit(u))
            self.unit_actions[unit] = action
        self.setMenu(menu)

    def set_unit(self, unit: UnitSystem) -> None:
        """Show ``unit`` as the current one."""
        self.setText(unit.value)
        for other, action in self.unit_actions.items():
            action.setChecked(other is unit)
