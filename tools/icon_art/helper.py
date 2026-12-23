"""Helper commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a helper command."""
    if name == "around":
        pen.line(VIOLET, "M10 14L24 5L39 14 M4 21V31L18 40 M44 21V31L30 40", 5)
        pen.cube(BLUE, 24, 23, 0.64)
    elif name.startswith("coplanar"):
        for x, y, c in (
            [(13, 23, BLUE), (34, 23, MINT)]
            if name.endswith("connected")
            else [(12, 30, BLUE), (36, 15, MINT)]
        ):
            pen.style.solid(pen.i, c, 7, 7, -7, 0, x, y)
    elif name == "inner_loops":
        pen.face(BLUE, "M3 7H45V41H3Z")
        pen.face(INDIGO, "M15 14H33V34H15Z", "54")
        pen.stroke(AMBER, "M15 14H33V34H15Z", 4)
    elif name == "loops":
        pen.style.solid(pen.i, BLUE, 13, 13, -13, 0, 24, 17)
        pen.style.pocket(pen.i, INDIGO, 8, 7, 24, 17)
        pen.line(MINT, "M4 17L24 6L44 17L24 28Z", 4)
    elif name == "same_axis":
        pen.line(INDIGO, "M24 3V44", 4)
        pen.style.tube(pen.i, MINT, 24, 30, 11, 5, 7)
        pen.style.tube(pen.i, BLUE, 24, 10, 17, 6, 8)
    elif name == "same_direction":
        pen.style.tube(pen.i, BLUE, 11, 15, 9, 5, 21)
        pen.style.tube(pen.i, MINT, 36, 20, 9, 5, 16)
        pen.mark("arrow", 24, 11, 0.46, VIOLET, 180)
    else:
        pen.line(INDIGO, "M5 40H42V5", 6)
        pen.line(MINT, "M5 32Q34 32 34 5", 7)
