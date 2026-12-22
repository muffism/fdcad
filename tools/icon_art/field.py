"""Field commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a field command."""
    if name == "body":
        pen.cube()
    elif name == "angle":
        pen.line(BLUE, "M42 40H5L35 5", 6)
        pen.line(AMBER, "M18 25Q26 30 26 39", 6)
    elif name == "axis":
        pen.line(INDIGO, "M24 4V42", 5)
        pen.line(BLUE, "M15 31C-5 29 2 14 24 14S52 30 30 31", 6)
        if pen.family == "field":
            pen.shape(MINT, 30, 23, 18, 31, 31, 39)
    elif name in ("dimension", "depth"):
        pen.line(INDIGO, "M5 8V40 M43 8V40", 4)
        pen.line(BLUE, "M8 23H40", 5)
        for x, a in [(13, 90), (35, -90)]:
            pen.mark("arrow", x, 23, 0.48, BLUE, a)
        if name == "depth":
            pen.rect(MINT, 3, 37, 42, 6)
    elif name == "point":
        pen.line(INDIGO, "M24 5V42 M5 23H43", 5)
        pen.dot(MINT, 24, 23, 11)
    elif name == "segment":
        pen.line(BLUE, "M8 38L39 8", 7)
        pen.dot(INDIGO, 8, 38, 7)
        pen.dot(MINT, 39, 8, 7)
    elif name == "regions":
        pen.rect(BLUE, 3, 8, 29, 30, 5)
        pen.dot(VIOLET, 32, 19, 13)
        pen.i.path(
            "M32 8V32A13 13 0 0 1 25 8Z",
            pen.i.grad(pen.style.M[MINT][1:4], (19, 8), (32, 30)),
        )
    elif name in ("expression", "value"):
        pen.line(INDIGO, "M4 18H16 M4 29H16", 5)
        pen.line(
            BLUE,
            "M23 9L43 37 M43 9L23 37" if name == "expression" else "M22 38L33 8L44 38 M27 27H39",
            6,
        )
    elif name == "plane":
        pen.i = pen.style.plane()
        return
    else:
        pen.style.sheet(pen.i, BLUE, [(2, 38), (13, 9), (46, 9), (35, 38)], 3)
        pen.line(MINT, "M13 29L18 17H35", 5)
