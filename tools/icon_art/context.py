"""Context commands."""

from .commands import Commands
from .group import INDIGO


def draw(pen: Commands, name: str) -> None:
    """Draw a context command."""
    if name == "edit_sketch":
        pen.i = pen.style.sketch()
        return
    if name == "edit":
        pen.mark("pen", 24, 23, 1)
    if name in ("show", "hide"):
        pen.mark("eye", 24, 23, 1)
        if name == "hide":
            pen.line(INDIGO, "M7 40L41 6", 7)
