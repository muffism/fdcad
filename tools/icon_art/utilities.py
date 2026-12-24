"""Tools commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a tools command."""
    if name == "bodies_by_size":
        pen.style.solid(pen.i, BLUE, 8, 8, -13, 4, 15, 20, 1)
        pen.style.solid(pen.i, INDIGO, 4, 4, -6, 3, 39, 31, 1)
    elif name == "bodies_to_files":
        pen.cube(BLUE, 15, 15, 0.66)
        pen.mark("page", 34, 32, 0.67, MINT)
        pen.line(INDIGO, "M9 31V38H17", 4)
    elif name == "configurations":
        pen.grid([BLUE, INDIGO, VIOLET, MINT])
        pen.line(SLATE, "M30 34H39", 4)
    elif name == "design_table":
        pen.rect(BLUE, 3, 4, 42, 38, 4)
        pen.rect(MINT, 18, 16, 27, 13)
        pen.line(SLATE, "M16 6V40 M5 15H43 M5 29H43", 3)
    elif name == "hole_table":
        pen.stroke(BLUE, "M4 6H44V42H4Z M22 6V42 M4 24H44", 3)
        for y in (15, 33):
            pen.i.ell(13, y, 5, 5, "none", pen.style.M[INDIGO][4], 3)
            pen.stroke(AMBER, f"M28 {y}H38", 4)
    elif name == "part_notes":
        pen.shape(AMBER, 4, 4, 44, 4, 44, 30, 31, 43, 4, 43, r=3)
        pen.face(AMBER, "M44 30H34Q31 30 31 33V43Z", "45")
        pen.stroke(AMBER, "M12 14H36M12 23H36M12 32H23", 3.6, 5)
    elif name == "properties":
        pen.mark("page", 23, 23, 1, BLUE)
        for y in (12, 23, 34):
            pen.rect(VIOLET, 9, y - 2, 10, 4)
            pen.rect(SLATE, 22, y - 2, 7 if y == 12 else 13, 4)
    elif name == "equations":
        pen.rect(INDIGO, 3, 3, 42, 40, 6)
        pen.line(SLATE, "M9 18H19 M9 28H19", 4)
        pen.line(MINT, "M36 10Q30 10 30 17Q30 23 25 23Q30 23 30 29Q30 36 36 36", 5)
    elif name == "expected_values":
        pen.rows(INDIGO)
        pen.mark("ok", 32, 29, 0.66)
    elif name == "goal_seek":
        pen.line(INDIGO, "M5 5V40H44", 5)
        pen.line(BLUE, "M6 34C31 34 16 9 43 9", 6)
        pen.dot(MINT, 26, 19, 8)
    elif name == "insert_library":
        for x, c, a in [(9, INDIGO, 0), (21, BLUE, 0), (36, MINT, -14)]:
            pen.group(x, 23, 1, a)
            pen.rect(c, 19, 5, 10, 36)
            pen.rect(SLATE, 20, 10, 8, 4)
            pen.end()
    elif name == "material":
        pen.cube()
        pen.shape(MINT, 25, 27, 44, 16, 44, 33, 25, 44)
        pen.line(INDIGO, "M30 32L40 26", 4)
    elif name == "named_items":
        pen.shape(VIOLET, 2, 26, 24, 4, 44, 4, 44, 24, 22, 45, r=5)
        pen.dot(INDIGO, 34, 14, 6)
        pen.dot(SLATE, 34, 14, 3)
        pen.line(MINT, "M13 25L22 34", 5)
    elif name == "slice":
        for j, c in enumerate((INDIGO, MINT, BLUE)):
            pen.style.sheet(
                pen.i,
                c,
                [(2, 41 - j * 11), (14, 25 - j * 11), (46, 25 - j * 11), (34, 41 - j * 11)],
                3,
            )
    elif name == "stats":
        for x, y, c in [(6, 21, INDIGO), (20, 4, BLUE), (34, 13, MINT)]:
            pen.rect(c, x, y, 10, 41 - y)
