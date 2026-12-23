"""Ribbon commands."""

from .commands import Commands
from .group import BLUE


def draw(pen: Commands, name: str) -> None:
    """Draw a ribbon command."""
    pen.line(BLUE, "M16 6L33 23L16 40" if name == "step_next" else "M32 6L15 23L32 40", 10)
