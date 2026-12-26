"""Field commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, VIOLET

#: Marks a copy of a tree icon as a filter.
FUNNEL = "M26 25H46L39 34V42L33 46V34Z"


def draw(pen: Commands, name: str) -> None:
    """Draw a field command."""
    if name == "body":
        pen.cube(BLUE, 21, 20, 0.84)
        pen.face(AMBER, FUNNEL, "24")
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
        pen.stroke(INDIGO, "M24 4V13M24 33V42M5 23H14M34 23H43", 4)
        pen.rect(MINT, 19, 18, 10, 10, 1)
    elif name == "segment":
        pen.stroke(BLUE, "M8 38L39 8", 5)
        pen.rect(INDIGO, 3, 33, 10, 10, 1)
        pen.rect(MINT, 34, 3, 10, 10, 1)
    elif name == "regions":
        pen.stroke(VIOLET, "M4 7H31V30H4ZM17 17H44V40H17Z", 3)
        pen.face(MINT, "M17 17H31V30H17Z", "14")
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
