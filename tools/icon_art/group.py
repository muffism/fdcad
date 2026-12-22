"""Drawing state shared by the icon groups."""

from __future__ import annotations

from types import ModuleType

from . import classic
from .shapes import Icon as Base

BLUE = "blue"
INDIGO = "indigo"
MINT = "mint"
CORAL = "coral"
AMBER = "amber"
VIOLET = "violet"
SLATE = "slate"


class Group:
    """Keep the current drawing and finish together."""

    def __init__(self, style: ModuleType, icons: dict[str, Base]) -> None:
        self.style = style
        self.icons = icons
        self.i: Base = style.Icon()

    def begin(self, name: str) -> None:
        """Pick colours and open a fresh drawing."""
        if self.style is classic:
            classic.prepare(name)
        self.i = self.style.Icon()
        self.icons[name] = self.i

    def face(self, colour: str, path: str, tones: str = "13") -> None:
        """Shade a surface from the upper left, reversing tones inside a recess."""
        shades = self.style.M[colour]
        self.i.path(path, self.i.grad([shades[int(j)] for j in tones], (12, 6), (32, 40)))

    def stroke(self, colour: str, path: str, width: float, tone: int = 3) -> None:
        """Draw a constant width edge without a second depth layer."""
        self.i.path(path, "none", self.style.M[colour][tone], width)
