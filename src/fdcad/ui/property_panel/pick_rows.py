"""Rows of the pick lists: labels that differ, a size in the tooltip, and which row the
user points at, so the view can show that item (DECISIONS D2943)."""

from __future__ import annotations

import copy
from collections import Counter
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem
from shiboken6 import isValid

from fdcad.core.units import Kind, UnitSystem
from fdcad.ui import strings

#: The label of a row without its number.
LABEL_ROLE = Qt.ItemDataRole.UserRole + 1


def label_of(item: QListWidgetItem) -> str:
    """The label of a row, without the number that tells it from the same labels."""
    stored = item.data(LABEL_ROLE)
    return stored if isinstance(stored, str) else item.text()


def number_rows(rows: QListWidget) -> None:
    """Number the rows that read the same: "Edge of Extrude 1 (2)"."""
    items = [rows.item(i) for i in range(rows.count())]
    many = Counter(label_of(i) for i in items)
    seen: Counter[str] = Counter()
    for item in items:
        label = label_of(item)
        seen[label] += 1
        if many[label] > 1:
            item.setData(LABEL_ROLE, label)
            item.setText(strings.PICK_NUMBERED.format(item=label, number=seen[label]))
        elif item.text() != label:
            item.setText(label)


def detail(label: str, ref: dict[str, Any], units: UnitSystem) -> str:
    """The tooltip of a row: the label and how large the item was when it was picked."""
    from fdcad.ui.property_panel.panel import format_value

    snap = ref.get("snapshot")
    if not isinstance(snap, dict):
        return label
    if isinstance(snap.get("radius"), int | float):
        size = format_value(float(snap["radius"]), Kind.LENGTH, units)
        return strings.PICK_RADIUS.format(item=label, size=size)
    if isinstance(snap.get("length"), int | float):
        size = format_value(float(snap["length"]), Kind.LENGTH, units)
        return strings.PICK_LENGTH.format(item=label, size=size)
    return label


class RowPointer(QObject):
    """Tells which picks of a list the user points at: the row under the cursor, else the
    selected rows. ``changed`` also comes when rows are added or removed."""

    changed = Signal()

    def __init__(self, rows: QListWidget) -> None:
        super().__init__(rows)
        self.rows = rows
        self._hovered: QListWidgetItem | None = None
        rows.setMouseTracking(True)
        rows.viewport().installEventFilter(self)
        rows.itemEntered.connect(self._enter)
        rows.itemSelectionChanged.connect(self.changed.emit)
        model = rows.model()
        model.rowsInserted.connect(lambda *_a: self._rows_changed())
        model.rowsRemoved.connect(lambda *_a: self._rows_changed())
        model.modelReset.connect(self._rows_changed)

    def refs(self) -> list[dict[str, Any]]:
        """Every pick in the list."""
        return self._data([self.rows.item(i) for i in range(self.rows.count())])

    def pointed(self) -> list[dict[str, Any]]:
        """The pick under the cursor, else the picks of the selected rows."""
        if self._hovered is not None:
            return self._data([self._hovered])
        return self._data(self.rows.selectedItems())

    @staticmethod
    def _data(items: list[QListWidgetItem]) -> list[dict[str, Any]]:
        found = [i.data(Qt.ItemDataRole.UserRole) for i in items]
        return [copy.deepcopy(d) for d in found if isinstance(d, dict)]

    def _enter(self, item: QListWidgetItem | None) -> None:
        self._hovered = item
        self.changed.emit()

    def _rows_changed(self) -> None:
        if not isValid(self.rows):
            return  # the list is being destroyed, and its rows with it
        self._hovered = None  # it may be the row that went
        number_rows(self.rows)
        self.changed.emit()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """The cursor left the list, or stands below its last row."""
        if self._hovered is not None and (
            event.type() == QEvent.Type.Leave
            or (
                event.type() == QEvent.Type.MouseMove
                and self.rows.itemAt(event.position().toPoint()) is None  # type: ignore[attr-defined]
            )
        ):
            self._enter(None)
        return super().eventFilter(watched, event)
