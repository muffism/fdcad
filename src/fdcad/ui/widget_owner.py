"""Give every widget in a layout to its parent, not to Python (D2981).

A row of controls is filled first and then put into the panel's layout. Qt makes
the panel the parent of the controls at that point. PySide 6.12.0 misses it: the
controls stay owned by Python as well. When Python then frees the panel, at a
garbage collection or while it shuts down, one control is deleted from both sides
and the process ends with a crash. PySide 6.12.1 mended this for ``addLayout`` but
not for ``QFormLayout.addRow`` with a layout.

``install`` wraps the five calls that take a layout. After each, the controls that
came along are given to their parent by ``setParent`` with the parent they already
have: Qt does nothing then, and PySide records who owns them.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any

import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QBoxLayout, QFormLayout, QGridLayout, QLayout, QWidget

_CALLS: tuple[tuple[type[QLayout], str], ...] = (
    (QBoxLayout, "addLayout"),
    (QBoxLayout, "insertLayout"),
    (QGridLayout, "addLayout"),
    (QFormLayout, "addRow"),
    (QFormLayout, "insertRow"),
)
_MARK = "_fdcad_gives_to_parent"


def python_owned(parent: QWidget) -> list[QWidget]:
    """The widgets directly in ``parent`` that Python would delete as well as Qt."""
    children = parent.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
    return [child for child in children if shiboken6.ownedByPython(child)]


def give_to_parent(parent: QWidget) -> None:
    """Make Qt the only owner of the widgets directly in ``parent``."""
    for child in python_owned(parent):
        child.setParent(parent)


def _wrapped(call: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(call)
    def with_owner(self: QLayout, *args: Any, **kwargs: Any) -> Any:
        result = call(self, *args, **kwargs)
        if any(isinstance(arg, QLayout) for arg in (*args, *kwargs.values())):
            parent = self.parentWidget()
            if parent is not None:
                give_to_parent(parent)
        return result

    setattr(with_owner, _MARK, True)
    return with_owner


def install() -> None:
    """Wrap the calls, once."""
    for layout, name in _CALLS:
        call = getattr(layout, name)
        if not hasattr(call, _MARK):
            setattr(layout, name, _wrapped(call))
