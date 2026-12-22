"""Edit commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a edit command."""
    if name in ("undo", "redo"):
        if name == "redo":
            pen.i.elements.append('<g transform="translate(48 0) scale(-1 1)">')
        pen.mark("undo", 24, 24, 1, BLUE)
        if name == "redo":
            pen.end()
    elif name == "repeat":
        for a in (0, 180):
            pen.group(24, 24, 1, a)
            pen.line(BLUE, "M5 19Q15 -3 36 12", 7)
            pen.shape(BLUE, 38, 2, 44, 20, 25, 18)
            pen.end()
    elif name == "delete":
        pen.shape(VIOLET, 9, 15, 39, 15, 35, 43, 13, 43, r=4)
        pen.line(INDIGO, "M6 10H42 M19 5H29", 6)
        pen.line(SLATE, "M20 22V34 M28 22V34", 3)
    elif name == "appearance":
        pen.i.path(
            "M24 44C-4 44 -6 4 23 3C46 2 54 31 35 29Q24 27 29 37Q32 44 24 44",
            pen.i.grad(pen.style.M[INDIGO][:5], (10, 1), (32, 40)),
        )
        for x, y, c in [(11, 26, MINT), (19, 13, AMBER), (34, 16, VIOLET)]:
            pen.dot(c, x, y, 5)
    elif name.startswith(("copy", "paste", "edit_by")):
        if name.startswith("copy"):
            pen.rect(INDIGO, 3, 3, 28, 29, 6)
            pen.rect(BLUE, 15, 15, 28, 28, 6)
        else:
            pen.rect(BLUE, 6, 6, 35, 37, 5)
            pen.rect(SLATE, 10, 10, 27, 28)
            if name.startswith("paste"):
                pen.rect(INDIGO, 15, 2, 18, 10)
            if "appearance" not in name:
                pen.line(INDIGO, "M15 18H31 M15 26H24", 4)
        if "appearance" in name:
            pen.mark("drop", 31, 29, 0.72, AMBER)
        if "rule" in name:
            pen.mark("pen")
    elif name == "discard_paused":
        pen.mark("undo", 20, 25, 0.86, INDIGO)
        pen.mark("pause", 36, 12, 0.49, AMBER)
    elif name == "continue_rebuild":
        pen.mark("arc", 24, 24, 0.96, BLUE)
        pen.mark("play", 25, 24, 0.5, MINT)
    else:
        pen.mark("arc", 23, 23, 0.94, INDIGO if name == "force_rebuild" else BLUE)
        if name == "rebuild_stay":
            pen.mark("pause", 36, 35, 0.53, VIOLET)
        elif name == "pause_rebuilds":
            pen.mark("pause", 23, 23, 0.45, AMBER)
        elif name == "force_rebuild":
            pen.mark("bolt", 23, 23, 0.64)
        else:
            pen.mark("box", 23, 23, 0.48, MINT)
