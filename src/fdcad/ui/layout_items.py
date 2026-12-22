"""Read what is in a layout without leaving a trap for a later crash (D2980).

``layout.itemAt(i)`` gives a Python object for an item that Qt made, and PySide
keeps that object for as long as the layout's own. It is not told when Qt deletes
the item, which happens when a row is removed or the widget in it is deleted. The
object then stands for an address that holds nothing. When a list row or a drop
down is made at that address and deleted later, PySide finds both objects there
and uses freed memory: the app ended in ``QFormLayout.removeRow`` on Windows and
in ``QListWidget.clear`` on the Mac.

So nothing in FDCAD calls ``itemAt`` itself. ``widget_at`` gives the widget at a
place and lets the item go at once. Code that needs the items asks ``item_at`` for
them inside ``reading()``, and they are let go when the outermost block ends. An
item must not be kept after that. UI thread only.

``takeAt`` and ``takeRow`` have the caller delete the item, and PySide does not do it:
each one leaked (D2986). ``take_widgets`` and ``take_form_widgets`` empty a layout and
delete its items, never the widgets.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Any

import shiboken6
from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLayout, QLayoutItem, QWidget

#: The items given out in the block that is open, by id, or None outside one.
_given: dict[int, QLayoutItem] | None = None


def let_go(items: list[QLayoutItem]) -> None:
    """End the Python objects of these items; the items themselves stay in their layout.

    Call it while Qt still has the items: before a row or a widget that was read is
    removed inside a ``reading()`` block.
    """
    other = QHBoxLayout()
    for item in items:
        if _given is not None:
            _given.pop(id(item), None)
        if isinstance(item, QLayout) or not shiboken6.isValid(item):
            continue  # a layout is an object of its own, and PySide knows when it goes
        if shiboken6.createdByPython(item):
            continue  # so is an item made in Python
        # Taking an item out of a layout it is not in does nothing in Qt, and it is
        # the one call that makes PySide drop the item's Python object.
        other.removeItem(item)


@contextlib.contextmanager
def reading() -> Iterator[None]:
    """Items from ``item_at`` may be used until the outermost of these blocks ends."""
    global _given
    if _given is not None:
        yield
        return
    _given = {}
    try:
        yield
    finally:
        given, _given = _given, None
        let_go(list((given or {}).values()))


def item_at(layout: QLayout, *place: Any) -> QLayoutItem | None:
    """``layout.itemAt(*place)``, for use inside ``reading()`` only."""
    if _given is None:
        raise RuntimeError("item_at is used inside reading() only")
    item: QLayoutItem | None = layout.itemAt(*place)
    if item is not None:
        _given[id(item)] = item
    return item


def widget_at(layout: QLayout, *place: Any) -> QWidget | None:
    """The widget at ``place`` of ``layout`` (an index, or a row and role of a form).

    A panel asks this about 3000 times while it opens, so it does not open a
    ``reading()`` block of its own."""
    item: QLayoutItem | None = layout.itemAt(*place)
    if item is None:
        return None
    widget: QWidget | None = item.widget()
    if _given is not None:
        _given[id(item)] = item
    else:
        let_go([item])
    return widget


def widgets_in(layout: QLayout) -> list[QWidget]:
    """The widgets that are items of ``layout`` itself, in its order."""
    with reading():
        found = [widget_at(layout, index) for index in range(layout.count())]
    return [widget for widget in found if widget is not None]


def take_widgets(layout: QLayout, keep: int = 0) -> list[QWidget]:
    """Empty ``layout`` from its start until ``keep`` items are left. Returns the widgets
    that were in it: they are alive, still children of their parent, and the caller's
    to delete later."""
    widgets = []
    while layout.count() > keep:
        widget = _end(layout.takeAt(0))
        if widget is not None:
            widgets.append(widget)
    return widgets


def take_form_widgets(form: QFormLayout) -> list[QWidget]:
    """Take every row out of ``form``. Returns the widgets as ``take_widgets`` does."""
    widgets = []
    while form.rowCount():
        row = form.takeRow(0)
        for item in (row.labelItem, row.fieldItem):
            widget = _end(item)
            if widget is not None:
                widgets.append(widget)
    return widgets


def _end(item: QLayoutItem | None) -> QWidget | None:
    """Delete an item that is in no layout any more, and give the widget it held."""
    if item is None:
        return None
    widget: QWidget | None = item.widget()
    shiboken6.delete(item)
    return widget
