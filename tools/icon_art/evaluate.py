"""Evaluate commands."""

from .commands import Commands
from .group import AMBER, BLUE, INDIGO, MINT, SLATE, VIOLET


def draw(pen: Commands, name: str) -> None:
    """Draw a evaluate command."""
    if name == "measure":
        pen.group(24, 24, 1, -45)
        pen.rect(BLUE, 1, 13, 46, 21, 4)
        for x in range(8, 44, 8):
            pen.line(SLATE, f"M{x} 14v{(10 if x % 16 else 6)}", 3)
        pen.end()
    elif name == "edge_angles":
        pen.shape(MINT, 7, 39, 24, 17, 32, 26, 34, 39)
        pen.line(BLUE, "M6 5V40H43 M7 39L37 6", 5)
    elif name in ("mass_properties", "print_estimate"):
        pen.line(INDIGO, "M16 16C14 0 34 0 32 16", 6)
        pen.shape(BLUE, 2, 42, 10, 14, 38, 14, 46, 42, r=4)
        if name == "print_estimate":
            pen.mark("clock", 29, 30, 0.65)
        else:
            pen.dot(INDIGO, 24, 28, 10)
            pen.dot(MINT, 24, 28, 5)
    elif name == "model_health":
        pen.mark("page", 21, 22, 0.96, BLUE)
        pen.line(SLATE, "M11 15H23 M11 23H19", 4)
        pen.mark("ok", 31, 33, 0.72)
    elif name == "geometry_check":
        pen.cube(BLUE, 20, 20, 0.88)
        pen.mark("glass", 32, 32, 0.65)
    elif name == "change_test":
        pen.stroke(BLUE, "M5 6V23 M43 6V23", 4)
        pen.face(AMBER, "M5 14L16 6V11H32V6L43 14L32 22V17H16V22Z", "24")
        pen.stroke(MINT, "M13 34L21 42L36 26", 5)
    elif name == "repair_references":
        pen.rect(INDIGO, 2, 3, 17, 16)
        pen.rect(BLUE, 28, 26, 17, 16)
        pen.line(MINT, "M10 24V35H22", 5)
        pen.shape(MINT, 17, 27, 27, 35, 17, 43)
    elif name == "compare_bodies":
        # The same block twice; what differs stands out.
        pen.style.solid(pen.i, BLUE, 6.2, 6.2, -16, 0, 12, 22, 1.4)
        pen.style.solid(pen.i, BLUE, 6.2, 6.2, -16, 0, 36, 22, 1.4)
        pen.style.solid(pen.i, AMBER, 6.2, 6.2, 0, 9, 36, 22, 1.4)
    elif name == "interference":
        pen.cube(BLUE, 17, 18, 0.71)
        pen.cube(INDIGO, 30, 27, 0.71)
        pen.style.solid(pen.i, AMBER, 5, 5, -6, 4, 24, 21)
    elif name == "cavities":
        pen.style.solid(pen.i, BLUE, 13, 13, -16, 0, 24, 16)
        pen.style.pocket(pen.i, INDIGO, 9, 9, 24, 16)
        pen.dot(MINT, 24, 14, 8, 6)
    elif name == "build_volume":
        pen.stroke(INDIGO, "M4 14L24 3L44 14V34L24 45L4 34Z M4 14L24 25L44 14 M24 25V45", 3)
        pen.style.solid(pen.i, BLUE, 7.5, 7.5, -8, 3, 24, 25, 1)
    elif name in ("layer_fit", "layer_preview"):
        for j in range(4):
            pen.style.solid(
                pen.i,
                MINT if j == 2 else BLUE,
                11 - j,
                11 - j,
                -4,
                0,
                20 if name == "layer_fit" else 24,
                31 - j * 7,
            )
        if name == "layer_fit":
            pen.mark("down", 37, 23, 0.7, AMBER)
    elif name == "manufacturing":
        pen.style.solid(pen.i, BLUE, 12, 12, -5, 0, 24, 29)
        pen.style.tube(pen.i, MINT, 24, 25, 11, 5, 5)
        pen.shape(INDIGO, 12, 3, 36, 3, 36, 14, 27, 23, 21, 23, 12, 14)
        pen.style.tube(pen.i, VIOLET, 24, 5, 12, 4, 7)
    elif name in ("zebra", "curvature_colors", "curvature_graph"):
        if name == "curvature_graph":
            for x, h in [(8, 10), (16, 22), (24, 24), (32, 16), (40, 6)]:
                pen.line(MINT, f"M{x} 34v-{h}", 5)
            pen.line(INDIGO, "M4 42Q19 26 44 34", 6)
        else:
            for j, c in enumerate(
                [INDIGO, SLATE, INDIGO, SLATE, INDIGO]
                if name == "zebra"
                else [INDIGO, BLUE, MINT, AMBER, VIOLET]
            ):
                x = 2 + j * 7
                pen.i.path(
                    f"M{x} 40q14 -6 10 -33h7q4 27 -10 33Z",
                    pen.i.grad(
                        [pen.style.M[c][4], pen.style.M[c][1], pen.style.M[c][3]],
                        (x, 40),
                        (x + 10, 7),
                    ),
                )
    elif name == "draft_analysis":
        pen.shape(BLUE, 3, 41, 13, 8, 34, 8, 44, 41)
        pen.shape(MINT, 29, 8, 35, 8, 45, 41, 34, 41)
        pen.mark("arrow", 21, 21, 0.68, AMBER, 180)
    elif name == "wall_thickness":
        pen.shape(BLUE, 4, 4, 16, 4, 16, 30, 44, 30, 44, 42, 4, 42)
        pen.rect(MINT, 4, 13, 12, 10)
        pen.mark("arrow", 32, 18, 0.62, AMBER, 90)
    elif name == "overhang":
        pen.shape(BLUE, 5, 43, 5, 5, 44, 5, 44, 16, 17, 16, 17, 43)
        pen.rect(AMBER, 18, 12, 26, 6)
        pen.mark("arrow", 31, 30, 0.55, AMBER)
    elif name == "undercut":
        pen.shape(BLUE, 3, 42, 3, 12, 14, 12, 14, 26, 34, 26, 34, 12, 45, 12, 45, 42)
        pen.mark("arrow", 24, 13, 0.59, VIOLET, 180)
    elif name == "cups_islands":
        pen.shape(INDIGO, 3, 3, 44, 3, 44, 40, 35, 40, 35, 12, 12, 12, 12, 40, 3, 40)
        pen.style.tube(pen.i, MINT, 24, 25, 8, 4, 12)
