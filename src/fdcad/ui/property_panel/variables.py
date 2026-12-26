"""Variables tab: a basic list of global variables (PLAN Phase 1; full manager in Phase 4)."""

from __future__ import annotations

import copy
from dataclasses import replace

from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from fdcad.core import configurations as configs
from fdcad.core.document.model import Document, Variable
from fdcad.core.equations import solve
from fdcad.core.equations.variable_types import guess_type, shown
from fdcad.core.units import ExpressionError, Kind
from fdcad.core.units.expressions import reserved_name, result_kind
from fdcad.ui.empty_state import EmptyOverlay
from fdcad.ui.equations.commands import DocumentChange
from fdcad.ui.property_panel.panel import format_value
from fdcad.ui.session import DocumentSession
from fdcad.ui.strings_feedback import NO_PART_VARIABLES, NO_VARIABLES

#: The name a row had when the table was filled (None for a new row).
_ORIGINAL_ROLE = Qt.ItemDataRole.UserRole
UNDO_TEXT = "Edit Variables"

ADD = "Add Variable"
REMOVE = "Remove Variable"
HEADERS = ["Name", "Kind", "Expression", "Value"]
_NAME, _KIND, _EXPRESSION, _VALUE = range(4)
KINDS = {Kind.LENGTH: "Length", Kind.ANGLE: "Angle", Kind.NUMBER: "Number"}


class _VariablesTable(QTableWidget):
    """A table where Tab goes from a name to its expression, then to the next name."""

    def moveCursor(  # noqa: N802
        self, action: QAbstractItemView.CursorAction, modifiers: Qt.KeyboardModifier
    ) -> QModelIndex:
        """Skip the kind box and the value, which take no typing, on Tab and Shift+Tab."""
        index = super().moveCursor(action, modifiers)
        steps = (
            QAbstractItemView.CursorAction.MoveNext,
            QAbstractItemView.CursorAction.MovePrevious,
        )
        if action in steps and index.isValid() and index.column() in (_KIND, _VALUE):
            step = 1 if action == steps[0] else -1
            cell = index.row() * self.columnCount() + index.column() + step
            cell %= self.rowCount() * self.columnCount()
            return self.model().index(*divmod(cell, self.columnCount()))
        return index


class VariablesPanel(QWidget):
    """Edits the active part's variables. Every change is one undoable command."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session: DocumentSession | None = None
        self.table = _VariablesTable(0, len(HEADERS))
        self.table.setHorizontalHeaderLabels(HEADERS)
        # Every column in view, also in a narrow panel (D1034): the kind is as wide
        # as its box, the other three share the rest. No row numbers.
        from PySide6.QtWidgets import QHeaderView

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(_KIND, QHeaderView.ResizeMode.Fixed)  # see _append
        header.setMinimumSectionSize(48)
        self.table.verticalHeader().hide()
        #: What the blank table says while it has no rows (D2702).
        self.empty = EmptyOverlay(self.table, NO_PART_VARIABLES)
        #: The left panel widens to this while the tab shows (``MainWindow``).
        self.preferred_width = 380
        self.message = QLabel()
        self.message.setWordWrap(True)
        add, remove = QPushButton(ADD), QPushButton(REMOVE)
        add.clicked.connect(self.add_row)
        remove.clicked.connect(self.remove_row)
        buttons = QHBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(remove)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        self.table.itemChanged.connect(self._edited)
        self._filling = False

    def set_session(self, session: DocumentSession | None) -> None:
        """Show ``session``'s variables."""
        if self.session is not None:
            self.session.rebuilt.disconnect(self.refresh)
        self.session = session
        if session is not None:
            session.rebuilt.connect(self.refresh)
        self.refresh()

    def refresh(self, *_args: object) -> None:
        """Fill the table from the document. Rows that are there stay, and so do the picked
        cell and the text being typed: a rebuild ends while the next cell is edited."""
        self._filling = True
        variables = self.session.document.variables if self.session is not None else []
        if self.table.rowCount() > len(variables):
            self.table.setRowCount(len(variables))
        for row, var in enumerate(variables):
            assert self.session is not None
            units = self.session.document.units
            value = shown(var) if var.type else format_value(var.value, var.kind, units)
            if row == self.table.rowCount():
                self._append(var.name, var.kind, var.expr, value, var.name)
                continue
            for column, words in ((_NAME, var.name), (_EXPRESSION, var.expr), (_VALUE, value)):
                item = self.table.item(row, column)
                if item is not None and item.text() != words:
                    item.setText(words)
            name_item, box = self.table.item(row, _NAME), self.table.cellWidget(row, _KIND)
            if name_item is not None:
                name_item.setData(_ORIGINAL_ROLE, var.name)
            if isinstance(box, QComboBox):
                box.setCurrentIndex(box.findData(var.kind))
        self._filling = False
        self.empty.setText(NO_VARIABLES if self.session is not None else NO_PART_VARIABLES)

    def _append(
        self, name: str, kind: Kind, expr: str, value: str, original: str | None = None
    ) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        name_item = QTableWidgetItem(name)
        name_item.setData(_ORIGINAL_ROLE, original)
        self.table.setItem(row, 0, name_item)
        box = QComboBox()
        for k, label in KINDS.items():
            box.addItem(label, k)
        box.setCurrentIndex(box.findData(kind))
        box.currentIndexChanged.connect(lambda _i: self._edited())
        self.table.setCellWidget(row, 1, box)
        # The header does not ask a box in a cell for its width: "Length" was cut to "Ler".
        width = max(self.table.columnWidth(_KIND), box.sizeHint().width())
        self.table.setColumnWidth(_KIND, width)
        self.table.setItem(row, 2, QTableWidgetItem(expr))
        value_item = QTableWidgetItem(value)
        value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 3, value_item)

    def _rows(self) -> list[tuple[Variable, str | None]]:
        """The rows as variables with the name each row started with. What the table does not
        show (comment, group, type, allowed values, CSV file) stays as it was."""
        assert self.session is not None
        old = {v.name: v for v in self.session.document.variables}
        out = []
        for row in range(self.table.rowCount()):
            name_item, expr_item = self.table.item(row, 0), self.table.item(row, 2)
            box = self.table.cellWidget(row, 1)
            kind = box.currentData() if isinstance(box, QComboBox) else Kind.LENGTH
            name = name_item.text().strip() if name_item else ""
            expr = expr_item.text().strip() if expr_item else ""
            original = name_item.data(_ORIGINAL_ROLE) if name_item is not None else None
            original = original if isinstance(original, str) else None
            before = old.get(original) if original is not None else None
            if before is None:
                var = Variable(name, kind, expr, 0.0, type=guess_type(expr, None))
            else:
                # The CSV file stays while the value is the one read (as in the manager).
                lookup = before.lookup if before.expr == expr else None
                var = replace(before, name=name, kind=kind, expr=expr, lookup=lookup)
            out.append((var, original))
        return out

    def add_row(self) -> None:
        """Add a new variable with a free name."""
        names = {v.name for v, _original in self._rows()} if self.session is not None else set()
        n = 1
        while f"Var{n}" in names:
            n += 1
        self._filling = True
        self._append(f"Var{n}", Kind.LENGTH, "10", "")
        self._filling = False
        self._edited()
        item = self.table.item(self.table.rowCount() - 1, _NAME)
        if item is not None:  # its name is what comes next: typing goes straight in
            self.table.setCurrentItem(item)
            self.table.editItem(item)

    def remove_row(self) -> None:
        """Remove the selected variable."""
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self._edited()

    def _kind_from_unit(self, item: QTableWidgetItem) -> None:
        """A value typed with a unit sets the kind: 45deg makes an angle, not an error."""
        assert self.session is not None
        box = self.table.cellWidget(item.row(), _KIND)
        try:
            kind = result_kind(
                item.text(), self.session.document.units, solve(self.session.document).namespace
            )
        except ExpressionError:
            return  # the solver says what is wrong
        if kind is not Kind.NUMBER and isinstance(box, QComboBox):
            self._filling = True
            box.setCurrentIndex(box.findData(kind))
            self._filling = False

    def _edited(self, changed: QTableWidgetItem | None = None) -> None:
        if self._filling or self.session is None:
            return
        if changed is not None and changed.column() == _EXPRESSION:
            self._kind_from_unit(changed)
        rows = self._rows()
        variables = [v for v, _original in rows]
        for var, original in rows:  # names no formula can use, as in the equations manager
            clash = reserved_name(var.name) if var.name != original else None
            if clash:
                self.message.setText(clash)
                return
        # Solve with the whole part, so formulas may use feature values (D390).
        work = copy.copy(self.session.document)
        work.variables = variables
        solution = solve(work)
        for var in variables:
            error = solution.errors.get(f"var:{var.name}")
            if error is not None:
                self.message.setText(f"Variable '{var.name}': {error}")
                return
            var.value = solution.values.get(f"var:{var.name}", var.value)
        self.message.clear()
        doc = self.session.document
        kept = {original: v.name for v, original in rows if original is not None}
        renamed = {v.name: kept.get(v.name) for v in doc.variables}

        def change(d: Document) -> None:
            d.variables = copy.deepcopy(variables)
            configs.follow_variables(d, renamed)

        command = DocumentChange(self.session, UNDO_TEXT, change)
        command.settles = True  # sketches keep the sizes nobody set (D3026)
        if command.changes_anything:
            self.session.undo.push(command)
        self._filling = True
        for row in range(self.table.rowCount()):  # later edits start from the new names
            item = self.table.item(row, 0)
            if item is not None:
                item.setData(_ORIGINAL_ROLE, item.text().strip())
        self._filling = False
