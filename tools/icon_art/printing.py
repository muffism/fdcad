"""Print commands."""

from .commands import Commands
from .group import BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a print command."""
    if name == "arrange":
        pen.style.sheet(pen.i, INDIGO, [(1, 41), (9, 9), (47, 9), (39, 41)], 4)
        pen.cube(BLUE, 16, 20, 0.49)
        pen.cube(MINT, 34, 18, 0.41)
        pen.rect(VIOLET, 7, 30, 19, 6)
    elif name == "bed_chamfer":
        pen.shape(BLUE, 6, 4, 42, 4, 42, 24, 33, 33, 15, 33, 6, 24)
        pen.shape(MINT, 6, 21, 15, 29, 33, 29, 42, 21, 42, 26, 33, 35, 15, 35, 6, 26)
        pen.rect(INDIGO, 2, 38, 44, 5)
    elif name in ("clear_orientation", "lay_flat", "suggest_orientation"):
        pen.rect(INDIGO, 2, 38, 44, 5)
        if name == "lay_flat":
            pen.group(18, 22, 0.74, 25)
            pen.cube()
            pen.end()
            pen.line(MINT, "M33 4Q44 12 39 24", 5)
            pen.shape(MINT, 30, 18, 44, 21, 35, 31)
        else:
            pen.cube(BLUE, 17, 24, 0.64)
            if name == "clear_orientation":
                pen.mark("x", 35, 12, 0.53, VIOLET)
            else:
                pen.line(MINT, "M12 6Q34 0 38 21", 5)
                pen.shape(MINT, 28, 17, 46, 14, 40, 29)
    elif name == "coating":
        pen.cube(VIOLET)
        pen.cube(BLUE, 24, 23, 0.78)
        pen.shape(MINT, 4, 15, 24, 3, 44, 15, 24, 26)
    elif name == "fit_calibration":
        pen.face(BLUE, "M3 13H45V36H3Z", "02")
        pen.face(BLUE, "M3 36H45V42H3Z", "35")
        for x, r in [(10, 4), (24, 5), (38, 6)]:
            pen.style.tube(pen.i, MINT, x, 8, 4, 2.5, 10)
            pen.i.ell(x, 29, r, r * 0.64, pen.style.M[INDIGO][5])
    elif name == "fix_overhangs":
        pen.shape(BLUE, 5, 43, 5, 5, 44, 5, 44, 16, 17, 16, 17, 43)
        pen.shape(MINT, 17, 16, 38, 16, 17, 37)
    elif name == "height_changes":
        pen.style.solid(pen.i, BLUE, 10, 10, -23, 0, 24, 12)
        for y in [16, 27]:
            pen.line(MINT, f"M3 {y}l21 11l21 -11", 5)
    elif name == "open_slicer":
        pen.line(INDIGO, "M5 41V6H43V41 M2 41H46", 5)
        pen.shape(BLUE, 15, 4, 33, 4, 33, 13, 24, 21, 15, 13)
        pen.style.solid(pen.i, MINT, 9, 9, -5, 0, 24, 26)
    elif name == "scale_to_fit":
        pen.line(INDIGO, "M14 5H5V14 M34 41H43V32 M34 5H43V14 M14 41H5V32", 5)
        pen.cube(MINT, 24, 23, 0.64)
    elif name == "keep_fit":
        pen.dot(BLUE, 24, 23, 21)
        pen.mark("ok", 24, 23, 0.78)
    elif name == "clear_fit":
        pen.rect(INDIGO, 4, 3, 40, 40, 6)
        pen.mark("x", 24, 23, 0.79, SLATE)
    else:
        pen.cube(BLUE, 18, 17, 0.77)
        pen.tray(31, 32, 0.65)
