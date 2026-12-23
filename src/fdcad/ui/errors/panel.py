"""Errors panel: every warning and error, its cause, fixes and feature (PLAN 5A item 7).

A table with the kind, the feature and the message, sorted by clicking a header,
with Show Errors and Show Warnings ticks (TR202, D820). Fixes are offered as
buttons and only run when clicked (CLAUDE.md rule 12).
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from typing import override

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fdcad.core.features.base import FeatureState, Fix, Issue
from fdcad.ui import strings
from fdcad.ui.icons import icon
from fdcad.ui.session import DocumentSession
from fdcad.ui.themes.theme import palette


@dataclass(frozen=True)
class Entry:
    """One row of the panel."""

    fid: str
    feature: str
    issue: Issue


def entries(session: DocumentSession) -> list[Entry]:
    """Issues of the last rebuild in tree order, errors first, without dismissed ones."""
    report = session.report
    if report is None:
        return []
    out: list[Entry] = []
    for feature in session.document.features:
        result = report.results.get(feature.id)
        if result is None:
            continue
        for issue in result.issues:
            if issue.state is FeatureState.OK:
                continue
            if (feature.id, issue.code) in session.dismissed and issue.code:
                continue
            out.append(Entry(feature.id, feature.name, issue))
    # Errors first; among them, those with a known cause first, in the cause's tree order,
    # so fixing the first row often fixes the ones after it (TR288).
    from fdcad.core.rebuild.causes import cause_in

    order = {f.id: i for i, f in enumerate(session.document.features)}

    def key(e: Entry) -> tuple[bool, int]:
        cause = cause_in(e.issue)
        return e.issue.state is not FeatureState.ERROR, order.get(
            cause, len(order)
        ) if cause else len(order)

    return sorted(out, key=key)


class _ProblemsTable(QTableWidget):
    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        header = self.horizontalHeader()
        metrics = header.fontMetrics()
        mark = header.style().pixelMetric(QStyle.PixelMetric.PM_HeaderMarkSize, None, header)

        def heading(text: str) -> int:
            return max(header.minimumSectionSize(), metrics.horizontalAdvance(text) + mark + 6)

        # Reserve the sort arrow even before the first click. Leave the remainder
        # to the message, including any space freed by the vertical scroll bar.
        width = self.viewport().width()
        warning = (
            self.fontMetrics().horizontalAdvance(strings.WARNING)
            + self.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize, None, self)
            + 14
        )
        kind = max(
            heading(strings.ERRORS_KIND),
            min((width - heading(strings.ERRORS_NAME) - 1) // 2, warning),
        )
        feature, message = strings.ERRORS_FEATURE, strings.ERRORS_MESSAGE
        if kind + heading(feature) + max(heading(message), kind + 1, heading(feature) + 1) > width:
            feature = strings.ERRORS_NAME
        if kind + heading(feature) + heading(message) > width:
            message = strings.ERRORS_ISSUE
        for column, words in ((1, feature), (2, message)):
            item = self.horizontalHeaderItem(column)
            if item is not None:  # set in __init__; None only for a table without headings
                item.setText(words)
        header.resizeSection(0, kind)
        header.resizeSection(1, heading(feature))


class ErrorsPanel(QWidget):
    """Lists problems; picking one highlights its geometry and shows its fixes."""

    highlight_requested = Signal(list)  # names of faces, edges and vertices
    feature_requested = Signal(str)  # feature id to open
    fix_requested = Signal(str, object)  # feature id, Fix
    count_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session: DocumentSession | None = None
        self.table = _ProblemsTable(0, 3)
        self.table.setObjectName("errors_table")
        self.table.setHorizontalHeaderLabels(
            [strings.ERRORS_KIND, strings.ERRORS_FEATURE, strings.ERRORS_MESSAGE]
        )
        header = self.table.horizontalHeader()
        # Qt otherwise sorts Kind descending as soon as sorting is enabled.
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.currentCellChanged.connect(lambda row, *_a: self._picked(self._entry_at(row)))
        self.show_errors = QCheckBox(strings.ERRORS_SHOW_ERRORS)
        self.show_warnings = QCheckBox(strings.ERRORS_SHOW_WARNINGS)
        for box in (self.show_errors, self.show_warnings):
            box.setChecked(True)
            box.toggled.connect(lambda _on: self.refresh())
        ticks = QHBoxLayout()
        ticks.addWidget(self.show_errors)
        ticks.addWidget(self.show_warnings)
        ticks.addStretch(1)
        # Wrap even unbroken feature names. Very long explanations scroll inside
        # the panel so the table and actions remain reachable.
        self.detail = QTextEdit()
        self.detail.setObjectName("error_detail")
        self.detail.setReadOnly(True)
        self.detail.setTabChangesFocus(True)
        self.detail.document().setDocumentMargin(0)
        self.detail.document().documentLayout().documentSizeChanged.connect(
            lambda size: self.detail.setMaximumHeight(size.toSize().height())
        )
        self._reveal = QTimer(self)
        self._reveal.setSingleShot(True)
        self._reveal.timeout.connect(self._show_current)
        self.fix_row = QHBoxLayout()
        self.open_button = QPushButton(strings.OPEN_FEATURE)
        self.open_button.clicked.connect(self._open)
        # The empty state (D2693): centred near the top in the muted colour, like the
        # tree's own hint, and it takes the table's room so the ticks stay at the top.
        self.empty = QLabel(strings.NO_PROBLEMS)
        self.empty.setObjectName("empty_state")
        self.empty.setWordWrap(True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addLayout(ticks)
        layout.addWidget(self.empty, 1)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.detail)
        layout.addLayout(self.fix_row)
        layout.addWidget(self.open_button)
        self.items: list[Entry] = []
        self.fix_buttons: list[QPushButton] = []
        self.refresh()

    def set_session(self, session: DocumentSession | None) -> None:
        """Show ``session``'s problems."""
        if self.session is not None:
            self.session.rebuilt.disconnect(self.refresh)
        if session is not self.session:
            self.items = []
        self.session = session
        if session is not None:
            session.rebuilt.connect(self.refresh)
        self.refresh()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        """Highlight the current problem when the user opens the tab."""
        super().showEvent(event)
        entry = self._entry_at(self.table.currentRow())
        if entry is not None:
            self.highlight_requested.emit(list(entry.issue.highlight))

    def refresh(self, *_args: object) -> None:
        """Fill the table from the last rebuild, with the kinds ticked."""
        previous = self._entry_at(self.table.currentRow())
        found = entries(self.session) if self.session is not None else []
        errors_on, warnings_on = self.show_errors.isChecked(), self.show_warnings.isChecked()
        self.items = [
            e for e in found if (errors_on if e.issue.state is FeatureState.ERROR else warnings_on)
        ]
        with QSignalBlocker(self.table):
            self._fill()
            if self.items:
                self.select(self._restore_index(previous))
        self.empty.setText(strings.NO_FILTER_MATCH if found else strings.NO_PROBLEMS)
        self.empty.setVisible(not self.items)
        self.table.setVisible(bool(self.items))
        self._picked(self._entry_at(self.table.currentRow()))
        self.count_changed.emit(len(found))

    def _restore_index(self, previous: Entry | None) -> int:
        """Prefer an exact match, then a unique code, then the first cause."""
        if previous is None:
            return 0
        matches = []
        for index, entry in enumerate(self.items):
            if (
                entry.fid == previous.fid
                and entry.issue.state is previous.issue.state
                and entry.issue.code == previous.issue.code
            ):
                if entry.issue.message == previous.issue.message:
                    return index
                if entry.issue.code:
                    matches.append(index)
        return matches[0] if len(matches) == 1 else 0

    def _fill(self) -> None:
        colors = palette()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self.items))
        for row, entry in enumerate(self.items):
            error = entry.issue.state is FeatureState.ERROR
            kind = QTableWidgetItem(strings.ERROR if error else strings.WARNING)
            # An icon too, so the state never shows by colour alone (U4.4).
            kind.setToolTip(kind.text())
            kind.setIcon(icon("tree.error_mark" if error else "tree.warning_mark"))
            kind.setForeground(QColor(colors.state_error if error else colors.state_warning))
            kind.setData(Qt.ItemDataRole.UserRole, row)
            name = QTableWidgetItem(entry.feature)
            name.setToolTip(entry.feature)
            message = QTableWidgetItem(entry.issue.message)
            message.setToolTip(entry.issue.message)
            for col, cell in enumerate((kind, name, message)):
                self.table.setItem(row, col, cell)
        self.table.setSortingEnabled(True)

    def _entry_at(self, row: int) -> Entry | None:
        """The entry shown in table row ``row`` (rows move when sorted)."""
        cell = self.table.item(row, 0) if row >= 0 else None
        index = cell.data(Qt.ItemDataRole.UserRole) if cell is not None else None
        return self.items[index] if isinstance(index, int) and index < len(self.items) else None

    def _clear_fixes(self) -> None:
        for button in self.fix_buttons:
            button.setEnabled(False)
            button.hide()
            self.fix_row.removeWidget(button)
            button.deleteLater()
        self.fix_buttons = []

    def _picked(self, entry: Entry | None) -> None:
        self._clear_fixes()
        self.detail.setVisible(entry is not None)
        self.open_button.setVisible(entry is not None)
        if entry is None:
            self.detail.clear()
            if self.isVisible():
                self.highlight_requested.emit([])
            return
        kind = strings.ERROR if entry.issue.state is FeatureState.ERROR else strings.WARNING
        self.detail.setHtml(
            f"<b>{kind}: {escape(entry.feature)}</b><br>{escape(entry.issue.message)}"
        )
        for fix in entry.issue.fixes:
            button = QPushButton(fix.label)
            button.clicked.connect(lambda _c=False, f=fix, fid=entry.fid: self._fix(fid, f))
            self.fix_row.addWidget(button)
            self.fix_buttons.append(button)
        if self.isVisible():
            self.highlight_requested.emit(list(entry.issue.highlight))
        self._reveal.start(0)

    def _show_current(self) -> None:
        """A longer explanation or a new fix row can shrink the table."""
        if (item := self.table.currentItem()) is not None:
            self.table.scrollToItem(item)

    def select(self, row: int) -> None:
        """Pick the ``row``th problem in the panel's own order (errors first)."""
        for r in range(self.table.rowCount()):
            cell = self.table.item(r, 0)
            if cell is not None and cell.data(Qt.ItemDataRole.UserRole) == row:
                self.table.setCurrentCell(r, 0)
                return

    def _fix(self, fid: str, fix: Fix) -> None:
        self.fix_requested.emit(fid, fix)

    def _open(self) -> None:
        entry = self._entry_at(self.table.currentRow())
        if entry is not None:
            self.feature_requested.emit(entry.fid)
