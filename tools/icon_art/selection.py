"""Select commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a select command."""
    if name in ("face", "edge", "vertex"):
        pen.cube()
        if name == "face":
            pen.shape(AMBER, 3, 15, 24, 3, 45, 15, 24, 27)
        elif name == "edge":
            pen.line(AMBER, "M5 15L24 26L43 15", 6)
        else:
            pen.rect(AMBER, 19, 21, 10, 10, 1)
    elif name in ("similar", "all"):
        pen.grid([MINT, MINT, MINT, MINT] if name == "all" else [MINT, INDIGO, INDIGO, MINT])
    elif name == "invert":
        pen.rect(INDIGO, 3, 9, 20, 29)
        pen.rect(MINT, 25, 9, 20, 29)
        pen.mark("arrow", 24, 24, 0.69, SLATE, -90)
    elif name == "paint":
        pen.line(MINT, "M5 40Q19 32 29 41", 6)
        pen.shape(BLUE, 6, 19, 23, 2, 42, 21, 25, 36)
        pen.shape(INDIGO, 6, 19, 23, 2, 31, 10, 14, 27)
        pen.mark("drop", 40, 34, 0.36)
    elif name == "lasso":
        pen.line(INDIGO, "M18 24C36 44 54 10 30 6S-7 26 17 31Q29 37 16 43", 6)
        pen.dot(MINT, 24, 17, 5)
    elif name == "in_volume":
        pen.cube(INDIGO)
        pen.cube(MINT, 24, 23, 0.56)
        pen.i.path(
            pen.style.rp([(3, 15), (24, 3), (45, 15), (24, 27)], 2),
            pen.style.M[BLUE][0],
            o=0.45,
        )
    elif name == "previous":
        pen.rect(BLUE, 16, 17, 27, 26, 5)
        pen.mark("undo", 18, 17, 0.75, VIOLET)
    elif name in ("other", "sets", "save_set"):
        for j in range(3):
            pen.dot(VIOLET, 7, 10 + j * 13, 4)
            pen.rect(BLUE, 15, 7 + j * 13, 26, 6)
        if name == "other":
            pen.cube(MINT, 33, 29, 0.64)
        if name == "save_set":
            pen.tray(32, 31, 0.63)
    else:
        if name.startswith("filter"):
            pen.shape(INDIGO, 2, 7, 39, 7, 25, 23, 25, 36, 14, 42, 14, 23)
            pen.dot(BLUE, 20, 7, 19, 5)
            if name == "filter_bar":
                pen.rect(MINT, 21, 27, 25, 16)
                pen.line(INDIGO, "M26 34H41", 3)
            if name == "filters_toggle":
                pen.rect(SLATE, 15, 25, 31, 18, 9)
                pen.dot(MINT, 37, 33, 8)
        elif name.startswith("only"):
            pen.line(INDIGO, "M31 8H43 M31 17H40", 5)
            pen.mark("x", 36, 34, 0.44, VIOLET)
        else:
            pen.cube(BLUE, 15, 16, 0.65)
            pen.mark("arrow", 33, 12, 0.51, INDIGO, -90)
        x, y = (14, 26) if name.startswith("only") else (34, 33)
        if name.endswith("bodies"):
            pen.cube(MINT, x, y, 0.6)
        if name.endswith("edges"):
            pen.line(AMBER, f"M{x - 10} {y + 10}l20 -20", 7)
        if name.endswith("faces"):
            pen.shape(MINT, x - 13, y, x, y - 10, x + 13, y, x, y + 10)
        if name.endswith("vertices"):
            pen.dot(AMBER, x, y, 9)
