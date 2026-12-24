"""Undo and Redo inside the reference panel (D3052), as in the feature panels (D3040).

A step is what the panel showed before a change and after it: the method, the picks, the
typed values and the tick boxes. The part's own undo stack is off meanwhile, because a
step of the part would change it under the panel.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from PySide6.QtGui import QUndoCommand

from fdcad.ui import strings

if TYPE_CHECKING:
    from fdcad.ui.reference_geometry.panel import ReferencePanel


@dataclass
class Shown:
    """What the panel shows."""

    method: str
    chosen: bool  # the user chose the method, it is not guessed any more
    active: int
    picks: list[dict[str, Any] | None]
    screen_normal: tuple[float, float, float] | None
    texts: dict[str, str] = field(default_factory=dict)
    ticks: dict[str, bool] = field(default_factory=dict)

    def typed_in(self, other: Shown) -> str:
        """The one value whose text differs from ``other``, or "" for any other change."""
        rest = (self.method, self.picks, self.ticks, self.screen_normal)
        if rest != (other.method, other.picks, other.ticks, other.screen_normal):
            return ""
        names = [n for n, text in self.texts.items() if text != other.texts.get(n)]
        return names[0] if len(names) == 1 else ""


class Step(QUndoCommand):
    """One change in the panel. What is typed in one field is one step."""

    def __init__(self, panel: ReferencePanel, before: Shown, after: Shown) -> None:
        super().__init__(strings.PANEL_CHANGE.format(name=panel.feature.name))
        self.panel, self.before, self.after = panel, before, after
        self.name = after.typed_in(before)
        self._shown = True  # the change is on screen when the step is made

    def id(self) -> int:
        """Steps of the same kind may merge: only typing does."""
        return 1 if self.name else -1

    def mergeWith(self, other: QUndoCommand) -> bool:  # noqa: N802
        """More typing in the same field goes on from this step."""
        if not isinstance(other, Step) or other.name != self.name:
            return False
        self.after = other.after
        self.setObsolete(self.after.texts == self.before.texts)
        return True

    def redo(self) -> None:
        """Show the panel after the change."""
        if not self._shown:
            self.panel.put_back(self.after)
        self._shown = True

    def undo(self) -> None:
        """Show the panel as it was before the change."""
        self._shown = False
        self.panel.put_back(self.before)
