"""File commands."""

from .commands import Commands
from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a file command."""
    if name == "mirror_part":
        # A left hand bracket and the right hand part made from it.
        pen.shape(BLUE, 3, 6, 13, 6, 13, 29, 20, 29, 20, 41, 3, 41)
        pen.shape(MINT, 45, 6, 35, 6, 35, 29, 28, 29, 28, 41, 45, 41)
        pen.line(VIOLET, "M24 4V43", 3)
        return
    if name.startswith("open"):
        pen.shape(INDIGO, 3, 38, 3, 6, 19, 6, 24, 11, 41, 11, 41, 38, r=4)
        pen.rect(SLATE, 7, 15, 32, 17)
        pen.shape(BLUE, 2, 41, 9, 19, 47, 19, 40, 41, r=4)
        if name != "open":
            pen.mark("eye", 27, 29, 0.8, SLATE)
    elif name == "close_all":
        pen.face(INDIGO, "M3 11H31V44H3Z")
        pen.face(BLUE, "M11 3H44V36H11Z", "12")
        pen.stroke(CORAL, "M19 11L36 28M36 11L19 28", 6, 4)
    elif name in ("new", "close", "revert", "save_template"):
        pen.mark("page", 26, 22, 0.93, BLUE)
        if name == "revert":
            pen.mark("undo", 19, 30, 0.78, INDIGO)
            return
        pen.mark(
            dict(new="plus", save_template="star").get(name, "x"),
            26,
            28,
            0.55 if name != "close" else 0.66,
            MINT if name == "new" else CORAL,
        )
    elif name == "save_image":
        pen.rect(BLUE, 3, 6, 42, 34, 5)
        pen.dot(AMBER, 33, 15, 6)
        pen.shape(MINT, 4, 39, 16, 19, 26, 31, 34, 24, 45, 39)
    elif name.startswith("save"):
        if name == "save_all":
            pen.rect(INDIGO, 10, 6, 35, 24, 4)
            pen.rect(BLUE, 6, 12, 35, 23, 4)
            pen.rect(SLATE, 10, 16, 27, 11)
            pen.mark("arrow", 23, 15, 0.65, MINT)
        if name in ("save", "save_all"):
            pen.shape(
                BLUE, 2, 23, 9, 23, 9, 34, 31, 34, 31, 23, 39, 23, 39, 43, 2, 43
            ) if name == "save_all" else pen.tray()
        elif name == "save_copy_open":
            pen.face(BLUE, "M3 28H10V37H38V28H45V44H3Z", "35")
            pen.face(BLUE, "M10 5H31V30H10Z")
            pen.face(AMBER, "M18 22L31 9H24V3H44V23H38V14L23 27Z", "24")
        else:
            pen.tray(18, 21, 0.78)
            pen.mark(
                dict(save_copy="page", save_as="pen", save_increment="plus")[name],
                35,
                33,
                0.57,
                VIOLET,
            )
    else:
        if name == "batch_export":
            pen.face(INDIGO, "M2 12H24V44H2Z")
            pen.face(BLUE, "M10 4H32V36H10Z")
            pen.face(AMBER, "M17 17H34V10L47 21L34 32V25H17Z", "24")
            return
        if name == "export_configs":
            pen.grid([BLUE, INDIGO, VIOLET, BLUE])
        if name == "export_bodies":
            pen.cube(BLUE, 14, 28, 0.6)
            pen.cube(INDIGO, 31, 15, 0.6)
        if name == "export_section":
            pen.cube(BLUE, 20, 20, 0.84)
            pen.style.sheet(pen.i, VIOLET, [(1, 20), (12, 13), (42, 13), (31, 23)], 2)
        if name == "export_flat":
            pen.style.sheet(pen.i, BLUE, [(1, 34), (11, 10), (43, 10), (33, 34)], 3)
            pen.line(INDIGO, "M16 30L22 14", 3)
        if name == "export_dxf":
            pen.shape(BLUE, 4, 39, 4, 5, 38, 5, 38, 17, 20, 17, 20, 39)
            pen.dot(INDIGO, 12, 12, 4)
        if name == "export_svg":
            pen.line(VIOLET, "M5 35C5 3 35 37 37 7", 6)
            for a, b in [(6, 34), (37, 7)]:
                pen.rect(BLUE, a - 5, b - 5, 10, 10)
        pen.mark("down", 34, 33, 0.61, MINT, -90)
