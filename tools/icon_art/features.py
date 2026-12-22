"""Shared feature drawings."""

from __future__ import annotations

import math
from collections.abc import Sequence

from . import classic
from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE, VIOLET, Group
from .shapes import Point, Points


class Features(Group):
    """Draw features."""

    def start(self, n: str) -> None:
        """Open a new icon with the group shadow."""
        self.begin("sketch.sketch" if n == "sketch" else "feature." + n)
        self.style.glow(self.i, 24, 41, 23, 6)

    def grad(self, c: str, k: str = "023", p: Point = (12, 6), q: Point = (32, 41)) -> str:
        """Read the shade indices in order from the current palette."""
        return self.i.grad([self.style.M[c][int(j)] for j in k], p, q)

    def facet(self, c: str, k: str, *pts: Point, r: float = 1.4, o: float = 1) -> None:
        """Shade a face between its highest and lowest vertices."""
        self.i.path(
            self.style.rp(pts, r),
            self.grad(c, k, min(pts, key=lambda t: t[1]), max(pts, key=lambda t: t[1])),
            o=o,
        )

    def path(self, d: str, c: str, k: str = "023", w: float = 0) -> None:
        """Fill a path or stroke it when a width is given."""
        if w:
            self.i.path(d, "none", self.grad(c, k), w)
        else:
            self.i.path(d, self.grad(c, k))

    def plate(
        self, c: str = BLUE, y: float = 26, h: float = 7, a: float = 13.4, x: float = 24
    ) -> None:
        """Project a square base plate."""
        self.style.solid(self.i, c, a, a, -h, 0, x, y)

    def cyl(
        self, c: str = BLUE, y: float = 11, h: float = 26, r: float = 16, x: float = 24
    ) -> None:
        """Shade a vertical cylinder."""
        self.style.tube(self.i, c, x, y, r, r * 0.37, h)

    def bore(self, x: float, y: float, r: float, c: str = CORAL) -> None:
        """Draw the rim and dark centre of a bore."""
        self.i.ell(x, y, r, r * 0.54, self.grad(c, "5432", (x - r, y), (x + r, y)))
        self.i.ell(x, y + r * 0.14, r * 0.72, r * 0.32, "#811C3B" if c == CORAL else "#233A91")

    def dot(self, x: float, y: float, r: float, c: str = AMBER) -> None:
        """Draw a highlighted point."""
        self.i.ell(x, y + 1, r, r, self.style.M[c][5])
        self.i.ell(x, y, r, r, self.grad(c, "123", (x - r, y - r), (x + r, y + r)))

    def arr(self, x: float, y: float, z: float, c: str = AMBER) -> None:
        """Place a vertical direction arrow."""
        self.style.arrow(self.i, x, y, z, c, 2.55, 6.6)

    def right(self, x: float, y: float, z: float, c: str = AMBER) -> None:
        """Place a horizontal direction arrow."""
        s = 1 if z > x else -1
        t = z - s * 8
        self.style.poly(
            self.i,
            [
                (x, y - 2.6),
                (t, y - 2.6),
                (t, y - 7),
                (z, y),
                (t, y + 7),
                (t, y + 2.6),
                (x, y + 2.6),
            ],
            c,
        )

    def cross(self, x: float, y: float) -> None:
        """Draw a removal mark."""
        for s in [-1, 1]:
            self.i.line([(x - 6, y - s * 6), (x + 6, y + s * 6)], self.grad(CORAL, "134"), 5.6)

    def band(self, y: float, c: str = AMBER, h: float = 7, r: float = 16) -> None:
        """Wrap a highlighted band around a cylinder."""
        self.path(
            f"M{24 - r} {y} c0 8 {2 * r} 8 {2 * r} 0 v{h} c0 8 {-2 * r} 8 {-2 * r} 0 Z", c, "1234"
        )

    def cube(self, x: float, y: float, c: str = BLUE, a: float = 6) -> None:
        """Draw an isometric block."""
        self.style.solid(self.i, c, a, a, -a, a * 0.7, x, y, 1.8)

    def rod(self, d: str, c: str = MINT, w: float = 5) -> None:
        """Draw a thick stroke with a shaded edge."""
        self.i.elements.append('<g transform="translate(.4 1.6)">')
        self.i.path(d, "none", self.style.M[c][5], w)
        self.i.elements.append("</g>")
        self.path(d, c, "123", w)

    def regular(self, x: float, y: float, r: float, n: int = 6, t: float = 0) -> list[Point]:
        """Return equally spaced vertices around a circle."""
        return [
            (x + r * math.cos(t + k * math.tau / n), y + r * math.sin(t + k * math.tau / n))
            for k in range(n)
        ]

    def table(
        self, x: float = 3, y: float = 5, w: float = 32, h: float = 35, c: str = BLUE
    ) -> None:
        """Draw a small table grid."""
        self.style.sheet(self.i, c, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], 3)
        for a in [1, 2]:
            self.i.line([(x, y + h * a / 3), (x + w, y + h * a / 3)], self.style.M[c][4], 2.6)
        self.i.line([(x + w * 0.4, y), (x + w * 0.4, y + h)], self.style.M[c][4], 2.6)

    def axes(self) -> None:
        """Draw three coordinate axes."""
        self.arr(20, 28, 2, MINT)
        self.right(18, 26, 46, CORAL)
        self.rod("M20 26 L7 39", BLUE)
        self.style.poly(self.i, [(2, 45), (5, 32), (15, 42)], BLUE)
        self.dot(20, 26, 4, AMBER)

    def strip(self, points: Points, colors: Sequence[str], dx: float = 13, dy: float = -8) -> None:
        """Extrude a bent strip along a receding edge."""
        if self.style is classic:
            classic.strip(self.i, points, colors, dx, dy)
            return
        for a, b, c in zip(points, points[1:], colors, strict=False):
            x, y = a
            u, v = b
            self.facet(c, "123", a, (x + dx, y + dy), (u + dx, v + dy), b)
        for a, b, c in zip(points, points[1:], colors, strict=False):
            self.i.line([a, b], self.style.M[c][4], 3.6)

    def flat(self, c: str = BLUE) -> None:
        """Draw a flat sheet before bending."""
        self.style.sheet(self.i, c, [(2, 37), (11, 10), (46, 10), (37, 37)], 3)

    def angle(self, c: str = MINT) -> None:
        """Draw a bent sheet in section."""
        self.strip([(5, 15), (5, 40), (31, 40)], [c, BLUE], 12, -8)

    def bar(self, x: float, y: float, w: float, h: float, c: str, depth: float = 5) -> None:
        """Project a rectangular bar with a receding end."""
        self.facet(c, "45", (x, y), (x + w, y), (x + w, y + h), (x, y + h))
        self.facet(c, "12", (x, y), (x + w, y), (x + w, y + h - depth), (x, y + h - depth))
        self.facet(c, "01", (x, y), (x + depth, y - depth), (x + w + depth, y - depth), (x + w, y))
        self.facet(
            c,
            "34",
            (x + w, y),
            (x + w + depth, y - depth),
            (x + w + depth, y + h - depth),
            (x + w, y + h),
        )

    def render(self) -> None:
        """Draw all groups."""
        self._profiles()
        self._patterns()
        self._bodies()
        self._sheets()
        self._joints()
        self._special()

    def _profiles(self) -> None:
        self.start("swept_cut")
        self.plate(BLUE, 20, 11)
        d = "M10 20 C17 7 30 33 38 18"
        self.path(d, CORAL, "543", 8)
        self.path("M10 21.5 C17 8.5 30 34.5 38 19.5", CORAL, "112", 4)
        self.arr(36, 2, 18)
        self.start("loft")
        self.plate(BLUE, 28, 5)
        self.path("M5 28 Q18 21 17 11 L36 11 Q34 22 43 28 L24 39Z", MINT, "123")
        self.path("M24 39 Q30 24 27 14 L36 11 Q34 22 43 28Z", MINT, "345")
        self.style.tube(self.i, MINT, 26.5, 11, 9.6, 4.6, 1)
        self.arr(10, 21, 2)
        self.start("lofted_cut")
        self.style.solid(self.i, BLUE, 13, 13, -15, 0, 24, 17, 1)
        # The square opening contracts to a circular floor below the top face.
        self.face(CORAL, "M7 17L24 7L41 17L24 27Z", "54")
        self.face(CORAL, "M7 17L24 7Q21 16 18 21L24 27Z", "42")
        self.face(CORAL, "M24 7L41 17L30 21Q27 16 24 7Z", "53")
        self.i.ell(24, 21, 6, 3, self.style.M[CORAL][1])
        for cut in [False, True]:
            self.start("revolved_cut" if cut else "revolve")
            c = CORAL if cut else MINT
            self.cyl(BLUE if cut else c, 32, 6, 17)
            self.cyl(c, 10, 22, 10)
            self.cyl(c, 9, 5, 13)
            self.bore(24, 9, 7, c)
            if cut:
                self.i.elements.append('<g transform="translate(48 0) scale(-1 1)">')
            self.path("M13 18 C-9 28 20 39 39 28", AMBER, "234", 6)
            self.style.poly(self.i, [(29, 23), (46, 21), (40, 36)], AMBER)
            if cut:
                self.i.elements.append("</g>")
        self.start("shell")
        self.plate(INDIGO, 15, 18)
        self.facet(AMBER, "45", (6, 15), (24, 5), (42, 15), (24, 26))
        self.facet(AMBER, "23", (24, 5), (42, 15), (42, 29), (24, 20))
        self.facet(AMBER, "01", (6, 24), (24, 15), (37, 22), (24, 32))
        self.facet(
            INDIGO, "23", (1, 15), (7, 18), (7, 31), (20, 38), (20, 26), (24, 28), (24, 46), (1, 33)
        )
        self.facet(INDIGO, "01", (7, 31), (11, 29), (23, 35), (20, 38))
        self.facet(INDIGO, "45", (7, 18), (11, 16), (11, 29), (7, 31))
        self.facet(AMBER, "01", (11, 22), (24, 15), (36, 22), (20, 34), (11, 29))
        self.facet(INDIGO, "23", (19, 25), (24, 28), (24, 43), (19, 39))
        self.facet(INDIGO, "01", (19, 25), (22, 23), (27, 26), (24, 28))
        self.start("hole")
        self.plate(BLUE, 18, 14)
        self.i.ell(24, 18, 15, 9, self.grad(INDIGO, "5432", (9, 18), (39, 18)))
        self.i.ell(24, 20.5, 13.4, 6.6, self.grad(SLATE, "12"))
        self.bore(24, 20, 9)
        self.start("sketch")
        self.style.sheet(self.i, SLATE, [(4, 7), (40, 7), (40, 42), (4, 42)], 4)
        self.path("M10 34 Q9 14 21 18 T26 31", BLUE, "234", 3.6)
        pencil = self.style.sketch()
        for _j, g in enumerate(pencil.definitions):
            self.i.definitions.append(g.replace('id="g', 'id="p'))
        self.i.elements.extend(b.replace("#g", "#p") for b in pencil.elements[4:])
        self.start("rib")
        self.plate()
        self.style.solid(self.i, BLUE, 13, 3, 0, 19, 33, 21)
        self.facet(MINT, "23", (9, 30), (26, 20), (26, 4))
        self.facet(MINT, "01", (9, 30), (26, 4), (32, 7), (15, 34))
        self.facet(MINT, "34", (15, 34), (32, 7), (32, 24))
        for n in ["draft", "roof"]:
            self.start(n)
            y = 9 if n == "draft" else 14
            self.plate(BLUE, 29, 5)
            self.facet(AMBER if y == 9 else MINT, "23", (2, 29), (13, y), (24, y + 6), (24, 42))
            self.facet(BLUE, "45", (24, 42), (24, y + 6), (35, y), (46, 29))
            self.facet(BLUE, "01", (13, y), (24, y - 6), (35, y), (24, y + 6))
            if y == 9:
                self.arr(40, 21, 3)
        self.start("dome")
        self.plate(BLUE, 28, 5, 12.5)
        self.path("M7 28C10 12 38 12 41 28A17 8 0 0 1 7 28Z", MINT, "00145")
        self.stroke(MINT, "M7 28A17 8 0 0 0 41 28", 2, 5)
        self.arr(24, 20, 2)
        self.start("wrap")
        self.cyl()
        self.path("M8 15 C9 23 37 25 40 14 V28 C37 39 9 37 8 29Z", AMBER, "1234")
        self.style.poly(self.i, [(16, 16), (30, 24), (16, 32)], VIOLET)
        self._shafts()

    def _shafts(self) -> None:
        """Show the cut depth at the shoulder and the pitch along the shaft."""
        self.start("ring_groove")
        self.cyl(BLUE, 27, 11, 15)
        self.cyl(CORAL, 17, 10, 11)
        self.cyl(BLUE, 10, 9, 15)
        self.start("oring_groove")
        self.plate(BLUE, 19, 12, 12)
        self.i.ell(24, 19, 15, 8, self.grad(CORAL, "54"))
        self.i.ell(24, 20, 14, 7, self.grad(CORAL, "32"))
        self.i.ell(24, 19, 9, 4.5, self.grad(BLUE, "12"))
        self.start("cosmetic_thread")
        self.cyl(BLUE, 10, 27, 14)
        for y in (12, 20, 28):
            self.stroke(AMBER, f"M11 {y}q1 3 6 5m5 2l6 1m5 0l4 -2", 2.8)
        self.start("modeled_thread")
        self.cyl(BLUE, 9, 29, 13)
        for y in (32, 23, 14):
            self.face(MINT, f"M11 {y}l-4 3v2c4 6 32 0 34 -9v-2l-4 -3c-3 7 -22 12 -26 9Z", "35")
            self.face(MINT, f"M11 {y}l-4 3c4 6 32 0 34 -9l-4 -3c-3 7 -22 12 -26 9Z", "02")

    def _patterns(self) -> None:
        self.start("shaft_shape")
        self.face(BLUE, "M7 11V36C7 40 15 44 24 44L41 36V11Z", "24")
        self.face(BLUE, "M7 11A17 8 0 1 1 41 11L24 19Q7 19 7 11Z", "01")
        self.face(CORAL, "M24 19L41 11V36L24 44Z", "24")
        self.start("corner_relief")
        self.plate(BLUE, 19, 13)
        self.bore(24, 28, 8)
        self.facet(CORAL, "35", (18, 29), (30, 29), (30, 42), (24, 45), (18, 42))
        for n in ["move_face", "offset_face", "delete_face", "merge_faces", "face_relation"]:
            self.start(n)
            self.plate(BLUE, 19, 13)
            if n == "offset_face":
                self.plate(MINT, 12, 2, 11)
                self.arr(24, 19, 1)
            elif n == "merge_faces":
                self.facet(MINT, "12", (2, 19), (24, 6), (46, 19), (24, 32))
                self.right(3, 16, 20)
                self.right(45, 16, 28)
            elif n == "face_relation":
                self.plate(VIOLET, 9, 3, 9)
                for y in (17, 24):
                    self.i.line([(17, y), (31, y)], self.style.M[AMBER][2], 4)
            else:
                self.facet(
                    CORAL if n.startswith("d") else MINT,
                    "23",
                    (24, 32),
                    (47, 19),
                    (47, 32),
                    (24, 45),
                )
                if n.startswith("d"):
                    self.cross(36, 12)
                else:
                    self.right(24, 13, 45)
        self.start("primitive")
        self.cyl(MINT, 10, 22, 11, 34)
        self.style.solid(self.i, BLUE, 9, 9, -18, 0, 18, 17, 1)
        self.start("circular_pattern")
        for j, (px, py) in enumerate(self.regular(24, 23, 16, 5, -1.57)):
            self.cyl(AMBER if not j else BLUE, py - 2, 7, 7, px)
        self.dot(24, 23, 4, VIOLET)
        for n in ["sketch_pattern", "curve_array"]:
            self.start(n)
            if n == "sketch_pattern":
                self.rod("M9 34 L16 10 L32 34 L39 10", VIOLET, 3)
                pts = [(9, 34), (16, 10), (32, 34), (39, 10)]
            else:
                self.rod("M9 37 Q1 1 39 10", VIOLET, 5)
                pts = [(9, 37), (12, 15), (38, 10)]
            for j, (x, y) in enumerate(pts):
                self.cube(x, y, AMBER if j == 0 else MINT, 5)
        self.start("table_pattern")
        self.table(2, 5, 24, 26)
        for x, y in [(37, 10), (37, 33), (16, 38)]:
            self.cube(x, y, AMBER, 5)
        for n in [
            "fill_pattern",
            "point_pattern",
            "perforation",
            "polygon_holes",
            "lightening_pockets",
            "lattice_fill",
        ]:
            self.start(n)
            self.style.sheet(self.i, BLUE, [(2, 38), (9, 7), (46, 7), (39, 38)], 4)
            if n == "polygon_holes":
                self.facet(CORAL, "54", *self.regular(24, 22, 15))
                self.facet(CORAL, "21", *self.regular(24, 24, 11))
            elif n == "lightening_pockets":
                for x, y, s in [(10, 33, 1), (38, 12, -1)]:
                    self.facet(
                        CORAL, "53", (x, y), (x + s * 5, y - s * 22), (x + s * 20, y - s * 22)
                    )
            elif n == "lattice_fill":
                for y in [13, 24]:
                    self.rod(f"M10 {y} l7 7 9 -7 7 7 7 -7", MINT, 4)
            else:
                pts = (
                    [(16, 15), (34, 15), (13, 29), (31, 29)]
                    if n == "fill_pattern"
                    else [(13, 29), (24, 21), (35, 13)]
                )
                if n == "perforation":
                    for y in (14, 23, 32):
                        for x in (12, 23, 34):
                            self.bore(x + (23 - y) * 0.22, y, 4.4)
                else:
                    for j, (x, y) in enumerate(pts):
                        self.cyl(
                            AMBER if not j else VIOLET if n == "point_pattern" else MINT, y, 5, 6, x
                        )
        self.start("pattern_chain")
        for x, y, c in [(9, 33, BLUE), (24, 33, BLUE), (23, 17, MINT), (38, 17, MINT)]:
            self.cube(x, y, c, 5)
        self.rod("M6 22 Q5 6 22 5", AMBER, 4)
        self.start("ref_plane")
        self.i = self.icons["feature.ref_plane"] = self.style.plane()
        self.i.elements.pop(3)
        self.start("ref_axis")
        self.plate(BLUE, 27, 4, 11)
        self.rod("M8 40 L38 6", VIOLET, 5)
        self.dot(23, 23, 5, AMBER)
        self.start("ref_point")
        self.stroke(BLUE, "M5 35L43 13M5 13L43 35", 3)
        self.i.ell(24, 24, 10, 10, "none", self.style.M[INDIGO][3], 3)
        self.face(AMBER, "M20 20H28V28H20Z")

    def _bodies(self) -> None:
        self.start("coord_system")
        self.axes()
        self.start("helix")
        for y in [7, 19, 31]:
            self.path(f"M11 {y} C11 {y - 7} 43 {y - 3} 37 {y + 4}", INDIGO, "345", 4.5)
            self.rod(f"M37 {y + 4} C33 {y + 9} 11 {y + 6} 11 {y + 12}", MINT, 5)
        self.start("transition_spiral")
        self.stroke(BLUE, "M4 38H17", 4)
        self.stroke(VIOLET, "M17 38C35 38 43 31 43 18C43 5 23 3 23 16Q23 23 30 21", 4)
        self.face(AMBER, "M13 34H21V42H13Z")
        self.start("projected_curve")
        self.plate(BLUE, 27, 5)
        self.rod("M11 28 Q19 17 24 26 T38 26", VIOLET, 3)
        self.rod("M9 10 Q18 1 24 9 T39 9", MINT, 4)
        self.arr(23, 10, 24)
        self.start("composite_curve")
        self.stroke(BLUE, "M4 38L19 23", 5)
        self.stroke(MINT, "M19 23C31 11 34 27 44 7", 5)
        self.face(AMBER, "M14 18H24V28H14Z")
        self.start("point_curve")
        self.stroke(VIOLET, "M6 35C6 17 15 9 24 20S42 23 42 8", 4)
        for x, y in ((6, 35), (24, 20), (42, 8)):
            self.face(AMBER, f"M{x - 4} {y - 4}h8v8h-8Z")
        self.start("sketch3d")
        self.plate(BLUE, 28, 3)
        self.facet(VIOLET, "12", (4, 28), (24, 17), (24, 2), (4, 12), o=0.83)
        self.rod("M9 18 L24 11 L24 27 L40 29", AMBER, 4)
        self.start("contour")
        # Translate the same profile along the length of the part.
        self.face(BLUE, "M3 16C16 16 14 31 25 31L45 19C34 19 36 4 23 4Z", "02")
        self.face(BLUE, "M3 16C16 16 14 31 25 31V43H3Z", "24")
        self.face(BLUE, "M25 31L45 19V31L25 43Z", "45")
        for x, y in [(8, 13), (13, 10), (18, 7)]:
            self.stroke(AMBER, f"M{x} {y}c13 0 11 15 22 15v12", 2.6)
        self.start("pipe")
        self.face(BLUE, "M5 38V27A22 22 0 0 1 27 5H43V21H27A6 6 0 0 0 21 27V38Z", "024")
        self.stroke(BLUE, "M10 36V27A17 17 0 0 1 27 10H41", 3, 0)
        self.i.ell(13, 38, 8, 5, self.grad(MINT, "13"))
        self.bore(13, 38, 6, INDIGO)
        self.start("sweep")
        self.face(MINT, "M3 13C23 13 12 31 32 31L44 24C24 24 35 6 15 6Z", "02")
        self.face(MINT, "M3 13C23 13 12 31 32 31V43C12 43 23 25 3 25Z", "24")
        self.face(AMBER, "M32 31L44 24V36L32 43Z", "13")
        for n in [
            "combine",
            "intersect",
            "linked_copy",
            "move_copy_body",
            "insert_part",
            "scale",
            "delete_body",
            "transform_handles",
            "bounding_box",
            "offset_body",
            "split",
            "split_for_print",
            "section_cut",
        ]:
            self.start(n)
            if n == "combine":
                self.cube(16, 19, BLUE, 9)
                self.cube(31, 27, MINT, 9)
            elif n == "intersect":
                # Two perpendicular bars. The common volume has the same projection.
                for a, b, c in [(18, 7, BLUE), (7, 18, INDIGO)]:
                    self.i.elements.append('<g opacity=".72">')
                    self.style.solid(self.i, c, a, b, -14, 0, 24, 17, 0.7)
                    self.i.elements.append("</g>")
                self.style.solid(self.i, AMBER, 7, 7, -14, 0, 24, 17, 0.7)
            elif n == "linked_copy":
                self.cube(11, 30)
                self.cube(37, 14, MINT)
                for x, y in [(20, 25), (28, 19)]:
                    self.rod(f"M{x - 4} {y + 3} l8 -6", AMBER, 7)
            elif n in ("insert_part", "move_copy_body"):
                self.cube(14, 30, BLUE, 8)
                self.cube(35, 13, MINT, 7)
                if n == "insert_part":
                    self.arr(35, 22, 44)
                else:
                    self.right(3, 10, 23)
            elif n == "scale":
                self.cube(28, 19, SLATE, 11)
                self.cube(14, 32, BLUE, 7)
                self.rod("M18 27 L37 8", AMBER)
                self.style.poly(self.i, [(27, 6), (43, 2), (40, 18)], AMBER)
            elif n == "delete_body":
                self.cube(21, 25, BLUE, 11)
                self.cross(37, 10)
            elif n == "transform_handles":
                self.cube(22, 27, INDIGO, 9)
                self.axes()
            elif n in ("bounding_box", "offset_body"):
                self.cube(24, 24, MINT, 7)
                if n == "offset_body":
                    self.cube(24, 23, VIOLET, 12)
                    self.i.elements.insert(-4, '<g opacity=".45">')
                    self.i.elements.append("</g>")
                else:
                    for x in (4, 44):
                        for y in (5, 42):
                            self.rod(
                                f"M{x} {y + (9 if y == 5 else -9)} V{y} "
                                f"H{x + (10 if x == 4 else -10)}",
                                BLUE,
                                4,
                            )
            elif n == "section_cut":
                self.plate(BLUE, 20, 12)
                self.facet(CORAL, "12", (2, 12), (45, 24), (45, 38), (2, 26), o=0.88)
            else:
                for x, c in [(12, BLUE), (36, MINT)]:
                    self.style.solid(self.i, c, 4.7, 7, -12, 11, x, 24)
                if n == "split":
                    self.facet(VIOLET, "13", (21, 9), (27, 3), (27, 39), (21, 45), o=0.85)
                else:
                    self.right(19, 8, 2, AMBER)
                    self.right(29, 8, 45, AMBER)
        self.start("base_flange")
        self.plate(BLUE, 23, 5)
        self.facet(MINT, "23", (1, 23), (24, 36), (24, 41), (1, 28))
        self.start("sheet_metal")
        self.plate(BLUE, 22, 4)
        self.arr(24, 1, 19)
        self.arr(24, 46, 29)
        self.start("edge_flange")
        self.angle()
        self.start("miter_flange")
        self.angle()
        self.facet(MINT, "34", (31, 40), (43, 32), (43, 7), (31, 15))
        self.facet(
            MINT, "12", (5, 15), (17, 7), (43, 7), (31, 15), (28, 13), (33, 10), (18, 10), (10, 15)
        )
        self.start("sketched_bend")
        self.face(BLUE, "M3 14L22 3V24L3 35Z", "13")
        self.face(BLUE, "M3 31L25 44L44 33V37L25 47L3 35Z", "45")
        self.face(BLUE, "M3 31L22 20L44 33L25 44Z", "01")
        self.stroke(AMBER, "M4 31L21 21", 4)
        self.stroke(VIOLET, "M14 35L19 32M26 28L30 26", 3)
        self.start("bend")
        self.face(BLUE, "M3 42V27A18 18 0 0 1 21 9H36V19H21A8 8 0 0 0 13 27V42Z", "24")
        self.face(BLUE, "M13 42V27A8 8 0 0 1 21 19H22V37Z", "45")
        self.face(BLUE, "M21 9L30 4H45L36 9Z", "01")
        self.face(BLUE, "M36 9L45 4V14L36 19Z", "45")
        self.face(AMBER, "M3 27A18 18 0 0 1 21 9L30 4A18 18 0 0 0 12 22Z", "01")
        self.face(AMBER, "M3 27A18 18 0 0 1 21 9V19A8 8 0 0 0 13 27Z", "13")

    def _sheets(self) -> None:
        self.start("hem")
        self.strip(
            [(4, 39), (26, 39), (31, 35), (32, 29), (27, 24), (6, 24)],
            [INDIGO, MINT, MINT, MINT, BLUE],
            12,
            -13,
        )
        self.start("jog")
        self.face(BLUE, "M3 13L14 6H25L14 13Z", "02")
        self.face(MINT, "M14 13L25 6L35 28L24 35Z", "13")
        self.face(BLUE, "M24 35L35 28H45L34 35Z", "02")
        self.face(BLUE, "M3 13H14L24 35H34V41H20L10 19H3Z", "35")
        self.face(BLUE, "M34 35L45 28V34L34 41Z", "45")
        self.start("closed_corner")
        self.facet(BLUE, "23", (4, 15), (24, 4), (24, 32), (4, 44))
        self.facet(BLUE, "45", (24, 4), (44, 15), (44, 44), (24, 32))
        self.rod("M24 6 V32", MINT, 5)
        self.start("break_corner")
        self.style.sheet(self.i, BLUE, [(4, 40), (8, 6), (31, 6), (44, 20), (40, 40)], 3)
        self.rod("M31 7 L43 20", CORAL, 5)
        self.start("rip")
        self.style.sheet(self.i, BLUE, [(2, 38), (9, 9), (23, 9), (16, 38)], 2)
        self.style.sheet(self.i, BLUE, [(25, 38), (32, 9), (46, 9), (39, 38)], 2)
        self.rod("M28 6 L20 40", CORAL, 4)
        self.start("gusset")
        self.angle(BLUE)
        self.facet(AMBER, "12", (5, 18), (14, 13), (32, 35), (23, 40))
        self.facet(AMBER, "34", (5, 18), (23, 40), (5, 40))
        self.start("tab_slot")
        self.plate(BLUE, 29, 4)
        self.facet(INDIGO, "54", (12, 28), (18, 24), (36, 31), (30, 35))
        self.style.sheet(
            self.i,
            MINT,
            [(7, 13), (18, 6), (41, 16), (31, 22), (25, 19), (25, 29), (15, 25), (15, 16)],
            1,
        )
        self.start("convert_sheet")
        self.cube(24, 15, BLUE, 8)
        self.plate(MINT, 30, 3)
        self.arr(40, 5, 24)
        self.start("insert_bends")
        self.strip(
            [(4, 17), (4, 34), (9, 40), (26, 40), (31, 34), (31, 17)],
            [BLUE, AMBER, BLUE, AMBER, BLUE],
        )
        self.start("cross_break")
        for a, b, c, k in [
            ((2, 37), (11, 9), BLUE, "23"),
            ((11, 9), (46, 9), MINT, "01"),
            ((46, 9), (37, 37), BLUE, "45"),
            ((37, 37), (2, 37), MINT, "23"),
        ]:
            self.facet(c, k, a, b, (24, 17))
        self.start("unfold")
        self.plate(BLUE, 27, 4)
        self.facet(MINT, "12", (2, 27), (24, 14), (46, 27), (24, 40))
        self.rod("M13 21 L35 33", BLUE, 3)
        self.rod("M9 19 Q18 0 36 12", AMBER, 4)
        self.style.poly(self.i, [(30, 15), (43, 19), (39, 5)], AMBER)
        self.start("fold")
        self.angle()
        self.rod("M34 26 Q32 10 19 13", AMBER, 4)
        self.style.poly(self.i, [(13, 12), (25, 5), (24, 19)], AMBER)
        self.start("flatten")
        self.strip([(3, 39), (17, 39), (32, 39)], [BLUE, MINT], 13, -10)
        self.strip([(5, 12), (5, 22), (19, 22)], [BLUE, BLUE], 9, -7)
        self.arr(37, 7, 26)
        self.start("form_tool")
        self.plate(BLUE, 29, 4)
        self.path("M7 28 Q16 26 16 13 H32 Q32 26 41 28 Q24 39 7 28", MINT)
        self.style.tube(self.i, MINT, 24, 12, 8, 4, 2)
        self.start("stamp")
        self.plate(BLUE, 25, 6)
        self.bore(24, 26, 13)
        self.cyl(AMBER, 6, 11, 9)
        self.start("flat_marks")
        self.flat()
        for d in ["M13 24 H35", "M27 14 L21 33"]:
            self.rod(d, VIOLET, 4)
        self.start("extend_wall")
        self.strip([(4, 41), (4, 15), (19, 15), (33, 15)], [BLUE, BLUE, MINT])
        self.right(15, 29, 45)
        self.start("sheet_corner_relief")
        self.angle(BLUE)
        self.bore(15, 34, 9)
        self.start("sheet_tab")
        self.plate(BLUE, 24, 4, 11, 20)
        self.style.sheet(self.i, MINT, [(28, 27), (38, 21), (47, 26), (37, 32)], 2)
        self.start("edit_bends")
        self.angle()
        pencil = self.style.sketch()
        self.i.definitions.extend(g.replace('id="g', 'id="p') for g in pencil.definitions)
        self.i.elements.extend(b.replace("#g", "#p") for b in pencil.elements[4:])
        for n in ["gauge_table", "bend_table", "bend_list", "sheet_rules"]:
            self.start(n)
            if n.endswith("table"):
                self.table(4, 5, 34, 34)
                if n == "gauge_table":
                    for y in [25, 32, 39]:
                        self.rod(f"M24 {y} h18", AMBER, 4)
                else:
                    self.rod("M24 40 V32 Q24 22 34 22 H43", MINT, 6)
            else:
                self.style.sheet(self.i, INDIGO, [(7, 4), (40, 4), (40, 41), (7, 41)], 3)
                if n == "bend_list":
                    for y in (11, 22, 33):
                        self.rod(f"M15 {y - 3} v6 h5", AMBER, 3)
                        self.rod(f"M26 {y} h8", SLATE, 3)
                else:
                    for y in (12, 21):
                        self.rod(f"M14 {y} h19", SLATE, 4)
                    self.rod("M19 32 L26 38 L43 22", MINT, 5)
        self.start("base_pad")
        self.plate(MINT, 29, 5)
        self.cube(24, 18, BLUE, 9)
        self.start("corner_ears")
        self.plate(BLUE, 23, 9, 10)
        for x, y in [(24, 16), (8, 26), (40, 26), (24, 36)]:
            self.cyl(AMBER, y, 4, 7, x)
        self.start("drain_holes")
        self.face(BLUE, "M3 6H11V24H37V6H45V32H3Z", "24")
        self.face(CORAL, "M19 24H29V32H19Z", "35")
        self.arr(24, 14, 44)
        self.start("mounting_boss")
        self.plate()
        for x in [5, 43]:
            self.facet(MINT, "23", (x, 29), (24, 10), (24, 34))
        self.cyl(MINT, 10, 21, 9)
        self.bore(24, 10, 6, INDIGO)

    def _joints(self) -> None:
        self.start("crush_ribs")
        self.style.tube(self.i, BLUE, 24, 10, 16, 7, 27)
        for rib in ("M7 13L13 19V42L5 37Z", "M21 18L28 23V44H20Z", "M40 13L43 37L35 42V19Z"):
            self.face(MINT, rib, "14")
        self.start("hose_fitting")
        # Across flats at the base, then the shoulders and the open end of the barb.
        self.face(BLUE, "M3 14L10 6H19L25 15V33L19 42H10L3 34Z", "13")
        self.face(BLUE, "M3 14H14L19 6H10Z", "01")
        self.face(BLUE, "M3 34H14L19 42H10Z", "45")
        self.face(BLUE, "M14 14L19 6L25 15V33L19 42L14 34Z", "35")
        self.i.path(
            "M19 16H42V32H19C14 32 14 16 19 16Z", self.grad(MINT, "1035", (19, 16), (19, 32))
        )
        for x in (23, 33):
            self.i.path(
                f"M{x} 12l9 4v16l-9 4c-6 0-6-24 0-24Z", self.grad(MINT, "1035", (x, 12), (x, 36))
            )
        self.i.ell(42, 24, 4, 8, self.grad(MINT, "14"))
        self.i.ell(42, 24, 2.5, 5.5, self.grad(INDIGO, "54"))
        self.i.ell(42.5, 24, 1.6, 4, "#233A91")
        self.start("knurl")
        self.cyl(INDIGO, 10, 27, 15)
        for y in [13, 21, 29]:
            self.rod(f"M11 {y} l12 10 14 -9", AMBER, 3.6)
            self.rod(f"M11 {y + 9} l12 -9 14 10", AMBER, 3.6)
        self.start("cable_tie")
        self.plate(BLUE, 30, 4)
        self.rod("M11 30 V15 C11 2 37 2 37 15 V25", MINT, 7)
        self.cube(35, 25, AMBER, 6)
        self.rod("M38 23 L44 12", MINT, 5)
        self.start("snap_hook")
        self.plate()
        self.facet(MINT, "34", (17, 32), (17, 6), (26, 9), (26, 36))
        self.facet(MINT, "12", (26, 36), (26, 9), (35, 4), (43, 15), (34, 19), (34, 31))
        self.facet(MINT, "01", (17, 6), (26, 1), (35, 4), (26, 9))
        self.start("snap_groove")
        self.plate(BLUE, 17, 16)
        self.facet(CORAL, "54", (9, 22), (21, 29), (21, 40), (9, 33))
        self.facet(CORAL, "12", (9, 22), (18, 16), (30, 23), (21, 29))
        self.start("lip_groove")
        self.plate(BLUE, 29, 5)
        self.style.pocket(self.i, CORAL, 9, 7, 24, 29)
        self.plate(MINT, 10, 4, 10)
        self.facet(MINT, "34", (12, 17), (24, 24), (36, 17), (36, 22), (24, 29), (12, 22))
        self.start("vent")
        self.flat()
        for y in [15, 24, 33]:
            offset = 10 + (24 - y) * 0.3
            self.rod(f"M{offset} {y} h26", INDIGO, 5)
            self.rod(f"M{offset} {y - 2} h26", MINT, 4)
        self.start("living_hinge")
        self.flat()
        for y in [15, 23, 31]:
            for x in [14, 30] if y != 23 else [9, 25]:
                self.rod(f"M{x} {y} h10", INDIGO, 3)
        self.start("hinge")
        for x in [3, 26]:
            self.style.sheet(self.i, BLUE, [(x, 8), (x + 19, 8), (x + 19, 37), (x, 37)], 2)
        for y in [6, 18, 30]:
            self.cyl(AMBER if y != 18 else MINT, y, 10, 6)
        self.start("finger_joint")
        self.face(BLUE, "M3 6H28V16H16V30H28V41H3Z")
        self.face(INDIGO, "M32 6H45V41H32V27H20V19H32Z")
        self.start("interlock")
        self.bar(3, 32, 36, 11, BLUE)
        self.bar(14, 21, 13, 12, BLUE)
        for x in (3, 29):
            self.bar(x, 10, 10, 17, MINT)
        self.bar(3, 9, 36, 9, MINT)
        self.start("half_lap")
        self.bar(3, 20, 36, 15, BLUE)
        self.style.sheet(self.i, MINT, [(9, 40), (26, 6), (39, 6), (22, 40)], 5)
        self.start("joint_helper")
        # An exploded mortise and tenon in elevation.
        self.face(BLUE, "M3 24H17V35H31V24H45V44H3Z")
        self.face(INDIGO, "M10 3H38V15H10Z")
        self.face(MINT, "M20 15H28V31H20Z", "14")
        self.start("inlay")
        self.plate(BLUE, 29, 5)
        self.style.pocket(self.i, INDIGO, 9, 6, 24, 29)
        self.facet(AMBER, "23", *self.regular(24, 15, 12, 5, -1.57))
        self.facet(AMBER, "01", *self.regular(24, 12, 12, 5, -1.57))
        self.start("twist_lock")
        self.cyl(BLUE, 11, 25, 17)
        self.rod("M19 17 V33 H33 V28", INDIGO, 6)
        self.dot(33, 28, 5, AMBER)
        self.start("face_seats")
        self.face(BLUE, "M3 33A21 21 0 0 1 45 33V40A21 21 0 0 0 3 40Z", "02")
        self.face(BLUE, "M3 40A21 21 0 0 1 45 40H37A13 13 0 0 0 11 40Z", "24")
        for angle in (-35, 0, 35):
            self.i.elements.append(f'<g transform="rotate({angle} 24 36)">')
            self.style.tube(self.i, MINT, 24, 6, 5, 2.5, 10)
            self.i.elements.append("</g>")
        self.start("stone_setting")
        self.cyl(BLUE, 33, 5, 16)
        self.facet(VIOLET, "13", (7, 16), (15, 6), (33, 6), (41, 16), (24, 34))
        self.facet(VIOLET, "24", (7, 16), (41, 16), (24, 34))
        self.facet(VIOLET, "12", (15, 16), (32, 16), (24, 34))
        for x in [9, 39]:
            self.rod(f"M{x} 17 L{x} 31 L24 36", AMBER, 5)
        self.start("sprue_tree")
        self.stroke(BLUE, "M24 12V42 M7 16L24 26L41 16 M7 29L24 39L41 29", 5)
        self.face(MINT, "M12 4H36L27 16H21Z", "14")
        self.i.ell(24, 5, 12, 3, self.grad(MINT, "54"))
        self.start("mark")
        self.plate(BLUE, 27, 6)
        self.rod("M13 26 L26 10 L30 32 M18 21 L29 25", AMBER, 4)
        self.start("landing_pad")
        self.face(BLUE, "M3 32L31 7L45 15L17 40Z", "02")
        self.face(BLUE, "M17 40L45 15V22L17 47Z", "45")
        self.face(BLUE, "M3 32L17 40V47L3 39Z", "23")
        self.face(MINT, "M7 18L23 9L39 18L23 27Z", "01")
        self.face(MINT, "M7 18L23 27V35L7 26Z", "23")
        self.face(MINT, "M23 27L39 18L23 35Z", "45")

    def _special(self) -> None:
        self.start("edge_profile")
        self.path("M5 10 H19 Q20 30 40 29 V42 H5Z", BLUE)
        self.rod("M6 10 H19 Q20 30 40 29", MINT, 6)
        self.start("mould_cavity")
        self.plate(INDIGO, 19, 14)
        self.path("M10 18 Q11 10 21 14 Q28 6 35 15 Q46 24 28 26 Q17 32 10 18Z", CORAL, "542")
        self.start("indent")
        self.bar(2, 28, 39, 14, BLUE)
        self.bar(10, 26, 23, 10, CORAL)
        self.bar(14, 9, 15, 22, VIOLET)
        self.start("surface_push")
        self.face(BLUE, "M3 22L10 16H45V35L38 41H3Z", "02")
        self.face(BLUE, "M38 22L45 16V35L38 41Z", "45")
        self.face(INDIGO, "M10 22L17 16C19 28 35 28 37 16L30 22C28 34 12 34 10 22Z", "53")
        self.face(BLUE, "M3 22H10C12 34 28 34 30 22H38V41H3Z", "24")
        self.stroke(INDIGO, "M10 22C12 34 28 34 30 22", 3)
        self.arr(23, 3, 23)
        self.start("deform_point")
        self.plate(BLUE, 29, 5, 12)
        self.face(INDIGO, "M4 29C15 29 18 26 24 17C30 26 33 29 44 29L24 40Z", "14")
        self.stroke(INDIGO, "M24 17Q24 34 35 34", 2, 1)
        self.arr(24, 18, 2)
        self.start("deform_curve")
        self.path("M4 25 Q24 -7 44 25 V39 Q24 16 4 39Z", BLUE)
        self.rod("M4 25 Q24 -7 44 25", MINT, 6)
        self.start("twist")
        self.path("M9 6 Q13 21 29 26 Q38 30 39 41 L9 41 Q10 31 21 24 Q36 16 39 6Z", INDIGO)
        self.path("M9 6 Q15 18 27 21 Q39 24 39 41 Q33 30 21 27 Q9 24 9 6Z", MINT)
        self.style.tube(self.i, MINT, 24, 6, 15, 4, 1)
        self.start("taper")
        self.path("M15 8 L6 36 Q24 47 42 36 L33 8Z", BLUE)
        self.cyl(MINT, 8, 2, 9)
        self.right(2, 19, 17)
        self.right(46, 19, 31)
        self.start("stretch")
        self.bar(12, 14, 19, 25, BLUE)
        self.arr(23, 19, 1)
        self.arr(23, 29, 46)
        self.start("flow")
        for y, c in [(27, BLUE), (36, MINT)]:
            self.rod(f"M5 {y} C20 {y} 18 {y - 35} 42 {y - 15}", c, 6)
        for n in ["import_mesh", "import_step"]:
            self.start(n)
            if n.endswith("step"):
                self.cube(29, 27, BLUE, 10)
            else:
                self.facet(VIOLET, "13", (10, 33), (31, 10), (44, 33), (29, 43))
                self.facet(VIOLET, "35", (31, 10), (44, 33), (29, 43))
                self.facet(VIOLET, "01", (10, 33), (31, 10), (29, 43))
            self.arr(10, 3, 23, MINT)
        self.start("sensor")
        self.stroke(BLUE, "M5 34A19 19 0 0 1 24 15", 6)
        self.stroke(CORAL, "M30 16A19 19 0 0 1 43 34", 6)
        self.face(AMBER, "M20 33L34 8L28 36Z", "24")
        self.i.ell(24, 34, 4, 4, self.grad(BLUE, "25"))
