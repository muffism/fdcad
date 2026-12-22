"""Corner commands."""

from .commands import Commands
from .group import BLUE, CORAL, SLATE


def draw(pen: Commands, name: str) -> None:
    """Draw a corner command."""
    if name == "exit_sketch":
        pen.rect(BLUE, 3, 5, 33, 34)
        pen.line(SLATE, "M9 25L15 14L22 21L28 11", 4)
    pen.mark(
        "x" if name == "cancel" else "ok",
        31 if name == "exit_sketch" else 24,
        32 if name == "exit_sketch" else 23,
        0.64 if name == "exit_sketch" else 0.94,
        CORAL,
    )
