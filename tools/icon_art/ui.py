"""Ui commands."""

from .commands import Commands
from .group import BLUE, INDIGO, MINT, SLATE


def draw(pen: Commands, name: str) -> None:
    """Draw a ui command."""
    if name == "tool":
        pen.face(BLUE, "M5 3H33L43 13V45H5Z", "34")
        pen.face(BLUE, "M33 3V13H43Z", "01")
        pen.stroke(SLATE, "M16 16C16 7 33 7 32 17C32 23 24 22 24 28", 4.5, 0)
        pen.i.ell(24, 36, 2.8, 2.8, "#FFFFFF")
    elif name == "close_tab":
        pen.mark("x", 24, 23, 0.94, BLUE)
    elif name in ("context_menu", "shortcut_bar"):
        if name == "context_menu":
            pen.rect(INDIGO, 5, 3, 38, 40, 6)
            pen.rows(SLATE)
        else:
            pen.rect(INDIGO, 2, 11, 44, 24, 7)
            for x in (11, 24, 37):
                pen.dot(MINT if x == 24 else SLATE, x, 23, 4.5)
    elif name == "fullscreen":
        pen.line(BLUE, "M17 5H5V17 M31 41H43V29 M31 5H43V17 M17 41H5V29", 7)
    elif name in ("info_mark", "question_mark"):
        pen.dot(BLUE, 24, 23, 21)
        if name == "info_mark":
            pen.dot(SLATE, 24, 12, 3.6)
            pen.line(SLATE, "M24 22V35", 7)
        else:
            pen.line(SLATE, "M16 16C16 5 36 7 31 18Q29 21 24 25V26", 6)
            pen.dot(SLATE, 24, 35, 3.5)
    elif name.startswith("pin"):
        pen.group(24, 23, 1, 0 if name == "pin_on" else 42)
        pen.line(INDIGO, "M24 22V44", 5)
        pen.shape(
            MINT if name == "pin_on" else BLUE,
            11,
            3,
            37,
            3,
            33,
            11,
            33,
            19,
            42,
            28,
            6,
            28,
            15,
            19,
            15,
            11,
        )
        pen.end()
    elif name == "preferences":
        for a in range(0, 360, 45):
            pen.group(24, 23, 1, a)
            pen.rect(BLUE, 19, 2, 10, 15)
            pen.end()
        pen.dot(BLUE, 24, 23, 17)
        pen.dot(INDIGO, 24, 23, 10)
        pen.dot(SLATE, 24, 23, 6)
    elif name == "reverse_direction":
        pen.mark("arrow", 13, 23, 0.68, BLUE, 180)
        pen.mark("arrow", 35, 23, 0.68, MINT)
    else:
        pen.rect(INDIGO, 3, 5, 42, 36, 5)
        pen.rect(SLATE, 7, 9, 34, 27)
        if name == "dock_panel":
            pen.rect(BLUE, 25, 5, 20, 36, 4)
        if name == "float_panel":
            pen.mark("arrow", 32, 16, 0.77, MINT, -135)
        if name == "toggle_left":
            pen.rect(BLUE, 3, 5, 17, 36, 4)
        if name == "toggle_toolbars":
            pen.rect(BLUE, 3, 5, 42, 16, 4)
