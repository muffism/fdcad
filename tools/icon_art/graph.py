"""Graph commands."""

from .commands import Commands
from .group import BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a graph command."""
    if name == "comment":
        pen.shape(BLUE, 3, 5, 45, 5, 45, 34, 22, 34, 9, 44, 9, 34, 3, 34, r=4)
        pen.line(SLATE, "M11 15H36 M11 24H26", 4)
    elif name == "set_position":
        pen.line(INDIGO, "M6 8H21 M6 20H21 M6 32H13", 5)
        pen.mark("arrow", 35, 14, 0.55, MINT)
        pen.rect(BLUE, 19, 27, 26, 15)
    elif name in ("group", "ungroup", "fit", "editor"):
        if name == "group":
            pen.rect(INDIGO, 2, 3, 44, 40, 6)
        if name == "ungroup":
            pen.line(VIOLET, "M14 4H4V14 M34 42H44V32", 5)
        if name == "fit":
            pen.line(INDIGO, "M13 4H4V13 M35 42H44V33 M35 4H44V13 M13 42H4V33", 5)
        if name == "editor":
            pen.line(INDIGO, "M13 10Q24 10 24 23T35 36 M24 23Q24 36 13 36", 5)
            for x, y, c in [(3, 3, BLUE), (3, 29, VIOLET), (26, 29, MINT)]:
                pen.rect(c, x, y, 19, 14, 4)
        else:
            pen.rect(BLUE, 8, 10, 18, 13)
            pen.rect(MINT, 22, 24, 18, 13)
    else:
        if name == "copy":
            pen.rect(INDIGO, 3, 3, 30, 24, 5)
        if name == "paste":
            pen.rect(INDIGO, 4, 7, 32, 36)
            pen.rect(VIOLET, 11, 2, 18, 10)
        x, y = (14, 18) if name in ("copy", "paste") else (3, 13)
        pen.rect(BLUE, x, y, 30, 24, 5)
        pen.rect(SLATE, x + 4, y + 5, 22, 5)
        if name in ("add_node", "delete"):
            pen.mark(
                "plus" if name == "add_node" else "x",
                35,
                13,
                0.54,
                MINT if name == "add_node" else VIOLET,
            )
