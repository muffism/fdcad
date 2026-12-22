"""Shows the picks of the open panel in the 3D view (DECISIONS D2943).

Every pick in the panel's lists is marked in the view, and pointing at a row or
selecting it marks that item in another colour. A pick taken out of a list loses its mark.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QWidget

from fdcad.ui.property_panel.pick_rows import RowPointer

if TYPE_CHECKING:
    from fdcad.core.naming.names import NamedShape
    from fdcad.ui.main_window.window import MainWindow


def shape_of(body: NamedShape, ref: dict[str, Any], whole_body: bool = False) -> Any:
    """The face, edge or vertex of ``body`` that ``ref`` names, or None. Two edges can
    share a name (D606): the one nearest to where it was picked is meant."""
    from fdcad.core.naming.select import curve_snapshot, shapes_for_names

    name = ref.get("name")
    if not isinstance(name, str):
        return None
    if ref.get("kind") == "face":
        face = body.face(name)
        if face is None or not whole_body:
            return face
        from fdcad.core.features.bodies import solid_of_face
        from fdcad.core.features.solids import solids

        index = solid_of_face(body.shape, face)
        return solids(body.shape)[index] if index >= 0 else face
    if ref.get("kind") == "vertex":
        return next(iter(shapes_for_names(body, [name])), None)
    if ref.get("kind") != "edge":
        return None
    found = body.edges(name)
    snapshot = ref.get("snapshot")
    if len(found) > 1 and isinstance(snapshot, dict) and "midpoint" in snapshot:
        found.sort(key=lambda e: math.dist(curve_snapshot(e)["midpoint"], snapshot["midpoint"]))
    return found[0] if found else None


class ShownPicks(QObject):
    """Keeps the marks in the view the same as the pick lists of the property panel."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__(window)
        self.window = window
        assert window.panel is not None
        self.panel = window.panel
        self._view: Any = None
        self._count = 0
        #: One update for all the changes of one turn of the event loop.
        self._soon = QTimer(self)
        self._soon.setSingleShot(True)
        self._soon.setInterval(0)
        self._soon.timeout.connect(self.refresh)
        self.panel.started.connect(self._started)
        self.panel.values_changed.connect(lambda _f: self._soon.start())
        self.panel.finished.connect(self.clear)

    def follow(self) -> None:
        """The part was built or drawn again: its marks went with the old part."""
        if self.panel.feature is not None:
            self._soon.start()

    def _started(self) -> None:
        self.clear()
        self._soon.start()

    def clear(self) -> None:
        """Remove every mark: the panel closed."""
        self._soon.stop()
        self._count = 0
        view, self._view = self._view, None
        if view is not None and not view.released:
            view.pick_marks.show([], [])

    def refresh(self) -> None:
        """Mark what the lists hold now."""
        tab = self.window.current
        panel = self.panel
        view: Any = tab.viewport if tab is not None else None
        report = tab.session.report if tab is not None else None
        if panel.feature is None or tab is None or report is None:
            return
        if panel.session is not tab.session or getattr(view, "pick_marks", None) is None:
            return
        from fdcad.core.features.preview import body_before

        lists = [p for p in panel.findChildren(RowPointer) if self._in_use(p.rows)]
        for pointer in lists:
            if not pointer.property("shown"):
                pointer.setProperty("shown", True)
                pointer.changed.connect(self._soon.start)
        body = body_before(tab.session.document, panel.feature, report.results) or report.body
        if body is None:
            return
        listed: list[Any] = []
        pointed: list[Any] = []
        for pointer in lists:
            whole = bool(pointer.property("bodies"))
            for refs, out in ((pointer.refs(), listed), (pointer.pointed(), pointed)):
                shapes = (shape_of(body, ref, whole) for ref in refs)
                out.extend(s for s in shapes if s is not None)
        count = sum(len(p.refs()) for p in lists)
        if count < self._count and view.selected():
            self._count = count
            view.clear_selection()  # the item clicked last may be the one that went
        self._count = count
        self._view = view
        view.pick_marks.show(listed, pointed)

    def _in_use(self, rows: QWidget) -> bool:
        """False for a list the feature's type does not use, which the form hides. A list
        on another tab of the panel is in use."""
        tabs = self.panel.page_tabs
        pages = list(tabs.pages.values()) if tabs is not None else []
        widget: QWidget | None = rows
        while widget is not None and widget is not self.panel:
            if widget.isHidden() and widget not in pages:
                return False
            widget = widget.parentWidget()
        return True
