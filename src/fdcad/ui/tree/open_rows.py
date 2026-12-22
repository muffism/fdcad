"""Keeps the rows the user opened open when the feature tree is filled again.

The tree makes new rows after every change and every rebuild, and new rows are closed.
Hiding a body closed the Solid Bodies folder, so the next body needed two clicks more.
"""

from __future__ import annotations

import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

#: A row's place: the names of its parents and its own, without the counts in them.
Key = tuple[str, ...]

_COUNT = re.compile(r" \(\d+\)$")


def _name(item: QTreeWidgetItem) -> str:
    fid = item.data(0, Qt.ItemDataRole.UserRole)
    return fid if isinstance(fid, str) else _COUNT.sub("", item.text(0))


def _walk(tree: QTreeWidget) -> list[tuple[Key, QTreeWidgetItem]]:
    """Every row that holds others, with its key. Two of one name (Identical Bodies)
    are told apart by their order."""
    out: list[tuple[Key, QTreeWidgetItem]] = []
    tops = (tree.topLevelItem(i) for i in range(tree.topLevelItemCount()))
    todo: list[tuple[Key, list[QTreeWidgetItem]]] = [((), [t for t in tops if t is not None])]
    while todo:
        above, rows = todo.pop()
        seen: dict[str, int] = {}
        for row in rows:
            if not row.childCount():
                continue
            name = _name(row)
            seen[name] = seen.get(name, 0) + 1
            key = (*above, f"{name}#{seen[name]}")
            out.append((key, row))
            children = (row.child(i) for i in range(row.childCount()))
            todo.append((key, [c for c in children if c is not None]))
    return out


def open_rows(tree: QTreeWidget) -> set[Key]:
    """The rows that are open now."""
    return {key for key, row in _walk(tree) if row.isExpanded()}


def reopen(tree: QTreeWidget, keys: set[Key]) -> None:
    """Open the rows that were open."""
    if keys:
        for key, row in _walk(tree):
            if key in keys:
                row.setExpanded(True)
