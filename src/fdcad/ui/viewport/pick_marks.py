"""Marks on the picks of the open panel (DECISIONS D2943).

The kernel's own highlight shows what was clicked last. The panel's lists can hold many
more picks, and a pick can be taken out of a list again, so the listed picks have marks
of their own: in the selection colour, and the one the user points at in the list in the
pre-selection colour, drawn through the part so it is seen on the far side too.
The faces of the feature under the cursor in the tree look the same (D2960).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fdcad.ui.viewport.widget import ViewportWidget


class PickMarks:
    """The marks in one 3D view. They are display only and never picked."""

    def __init__(self, view: ViewportWidget) -> None:
        self.view = view
        self.listed: list[Any] = []
        self.pointed: list[Any] = []
        self.hovered: list[Any] = []
        self._items: list[Any] = []
        self._selected: list[Any] = []

    def set_selected(self, shapes: list[Any]) -> None:
        """The view's selection changed. What it shows gets no mark on top, or it would
        be tinted twice and look different from the other picks."""
        self._selected = list(shapes)
        if self.listed:
            self.restyle()
            if self.view._view is not None:
                self.view._context.UpdateCurrentViewer()

    def show(self, listed: list[Any], pointed: list[Any]) -> None:
        """Mark the shapes ``listed``, and ``pointed`` as the ones pointed at."""
        if not (listed or pointed or self.listed or self.pointed):
            return
        self.listed, self.pointed = list(listed), list(pointed)
        self.restyle()
        if self.view._view is not None:
            self.view._context.UpdateCurrentViewer()

    def hover(self, shapes: list[Any]) -> None:
        """Mark the faces of the feature under the cursor in the tree (D2960)."""
        if not (shapes or self.hovered):
            return
        self.hovered = list(shapes)
        self.restyle()
        if self.view._view is not None:
            self.view._context.UpdateCurrentViewer()

    def clear(self) -> None:
        """Remove the marks without drawing: the part they lie on is going."""
        self.listed, self.pointed, self.hovered = [], [], []
        self.restyle()

    def forget(self) -> None:
        """Drop the items without touching the view, which is being freed."""
        self.listed, self.pointed, self.hovered = [], [], []
        self._items, self._selected = [], []

    def restyle(self) -> None:
        """Draw the marks again: new shapes, another theme or another screen scale."""
        context = self.view._context
        for item in self._items:
            context.Remove(item, False)
        self._items = []
        if self.view._view is None:
            return
        shown = [*self.pointed, *self._selected]
        rest = [s for s in self.listed if not any(s.IsSame(p) for p in shown)]
        for shapes, selected in ((rest, True), (self.pointed, False), (self.hovered, False)):
            if shapes:
                self._items.append(self._mark(shapes, selected))

    def _mark(self, shapes: list[Any], selected: bool) -> Any:
        from OCP.AIS import AIS_Shaded, AIS_Shape
        from OCP.Graphic3d import Graphic3d_ZLayerId_Top, Graphic3d_ZLayerId_TopOSD
        from OCP.PrsMgr import PrsMgr_TOP_AllView

        from fdcad.core.features.solids import compound
        from fdcad.ui.viewport import look

        view = self.view
        palette = view._palette
        item = AIS_Shape(shapes[0] if len(shapes) == 1 else compound(shapes))
        item.SetTypeOfPresentation(PrsMgr_TOP_AllView)  # not for the hidden line pass
        look.style_highlight(
            item.Attributes(),
            palette.selection if selected else palette.preselection,
            selected,
            view._dpr,
        )
        look.drop_face_curves(item.Attributes())
        item.SetZLayer(Graphic3d_ZLayerId_Top if selected else Graphic3d_ZLayerId_TopOSD)
        view._context.Display(item, AIS_Shaded, -1, False)  # -1: never picked
        view._context.Deactivate(item)
        return item
