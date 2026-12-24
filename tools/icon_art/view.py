"""View drawings."""

from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE, VIOLET
from .sketch_view import SketchView


class View(SketchView):
    """Draw the view group."""

    family = "view"

    def render(self) -> None:
        """Draw all view icons."""
        self.start("section")
        self.cube(BLUE, 11, 24, 23, 9)
        self.style.sheet(self.i, AMBER, [(5, 23), (24, 12), (43, 23), (24, 34)], 2)
        self.line("M6 13L12 10M19 6L24 3L29 6M36 10L42 13", INDIGO, 3)
        self.start("fit")
        self.frame()
        self.cube(BLUE, 8, 24, 18, 10)
        for n in ["zoom_area", "zoom_in", "zoom_out", "zoom_selection"]:
            self.start(n)
            if n == "zoom_area":
                self.line("M5 13V5H13M21 5H29V10M5 21V29H11", VIOLET, 4)
                self.lens(26, 25, 11)
            else:
                self.lens(19, 18, 14)
            if n == "zoom_selection":
                self.cube(AMBER, 7.5, 19, 14, 8)
            elif n != "zoom_area":
                x, y = (19, 18)
                self.line(
                    f"M{x - 7} {y}h14" + (f"M{x} {y - 7}v14" if n == "zoom_in" else ""),
                    MINT if n == "zoom_in" else CORAL,
                    4.5,
                )
        for n in [
            "previous",
            "redraw",
            "orientation",
            "display_states",
            "set_view_as",
            "save_view",
            "reset_views",
            "standard_views",
            "selector",
        ]:
            self.start(n)
            if n == "previous":
                self.monitor()
                self.line("M12 18H34", BLUE)
                self.head(14, 18, 180, BLUE, 8)
            if n == "redraw":
                self.monitor()
                self.line("M32 20A8 8 0 1 1 28 12", MINT, 4)
                self.head(30, 13, 45, MINT, 5)
            if n == "orientation":
                self.box(3, 4, 42, 38, INDIGO, 4)
                self.box(6, 13, 36, 26, SLATE, 2)
                self.cube(BLUE, 8, 24, 20, 9)
            if n == "display_states":
                self.box(4, 13, 26, 23, BLUE)
                self.i.elements.append('<g opacity=".77">')
                self.box(17, 5, 26, 23, VIOLET)
                self.i.elements.append("</g>")
                self.line("M14 42H34", INDIGO, 3)
            if n in ["save_view", "set_view_as", "reset_views", "standard_views", "selector"]:
                self.cube(BLUE, 9, 26 if n == "standard_views" else 20, 15, 13)
                if n == "save_view":
                    self.plus()
                if n == "set_view_as":
                    self.check()
                if n == "reset_views":
                    self.line("M43 31A10 10 0 1 1 37 22", AMBER)
                    self.head(38, 23, 40, AMBER, 6)
                if n == "standard_views":
                    self.line("M6 41L20 27", AMBER, 6)
                    self.head(20, 27, -45, AMBER, 7)
                if n == "selector":
                    self.shape([(20, 24), (35, 15), (35, 28), (20, 37)], MINT)
                    self.cursor(27, 24, 0.53, AMBER)
        front = [(5, 16), (31, 16), (31, 42), (5, 42)]
        back = [(16, 5), (42, 5), (42, 31), (16, 31)]
        faces = {"front": front, "back": back}
        for j, n in enumerate(["top", "right", "bottom", "left"]):
            k = (j + 1) % 4
            faces[n] = [front[j], front[k], back[k], back[j]]
        for n in faces:
            self.start(n)
            for f in ["back", "left", "bottom", "front", "top", "right"]:
                if f == n:
                    continue
                self.i.path(
                    self.style.rp(faces[f], 1.5),
                    self.style.M[BLUE][2 if f == "right" else 1],
                    o=0.33,
                )
            self.line("M5 16L16 5H42V31L31 42H5V16H31V42M31 16L42 5", BLUE, 3)
            self.shape(faces[n], MINT if n in ["front", "right", "top"] else AMBER, 2)
            if n == "back":
                self.line("M5 16H31V42", BLUE, 3)
        self.start("iso")
        a, b, c, d = (4, 16), (24, 4), (44, 16), (24, 28)
        self.shape([a, d, (24, 43), (4, 31)], BLUE)
        self.shape([d, c, (44, 31), (24, 43)], INDIGO)
        self.style.sheet(self.i, BLUE, [a, b, c, d], 2)
        self.dot(24, 28, 4, AMBER)
        self.start("dimetric")
        self.face(BLUE, "M3 10L24 5L45 10L24 15Z", "01")
        self.face(BLUE, "M3 10L24 15V43L3 38Z", "23")
        self.face(INDIGO, "M24 15L45 10V38L24 43Z", "34")
        self.start("trimetric")
        self.face(BLUE, "M3 16L14 3L45 10L34 23Z", "01")
        self.face(BLUE, "M3 16L34 23V45L3 38Z", "23")
        self.face(INDIGO, "M34 23L45 10V32L34 45Z", "34")
        self.start("perspective")
        self.shape([(6, 16), (41, 5), (41, 21), (6, 41)], INDIGO)
        self.shape([(6, 16), (41, 5), (30, 16)], MINT)
        self.box(5, 16, 25, 25)
        self.dot(41, 5, 4)
        self.start("home")
        self.box(9, 19, 30, 22, BLUE)
        self.shape([(1, 22), (24, 2), (46, 22), (39, 26), (24, 13), (8, 26)], INDIGO)
        self.box(19, 26, 10, 15, AMBER)
        self.start("temporary_axes")
        self.style.tube(self.i, BLUE, 24, 12, 14, 6, 22)
        self.line("M24 3V15M24 22V29M24 36V43", AMBER, 4)
        self.start("mirror_image")
        self.line("M24 4V42", VIOLET, 3)
        self.shape([(2, 36), (17, 8), (17, 36)])
        self.line("M31 9V17M31 26V36H39M43 31L40 25M37 19L34 14", MINT, 4)
        self.start("visibility")
        self.eye()
        self.start("all_dimensions")
        self.line("M12 6H36M12 15H30M5 24V40M43 24V40", BLUE, 4)
        self.line("M9 32H39", AMBER, 4)
        self.head(12, 32, 180, AMBER, 6)
        self.head(36, 32, 0, AMBER, 6)
        for n in ["one", "side", "stacked", "four"]:
            self.start("split_" + n)
            nx = 2 if n in ["side", "four"] else 1
            ny = 2 if n in ["stacked", "four"] else 1
            for x in range(nx):
                for y in range(ny):
                    self.box(
                        3 + 22 * x,
                        6 + 19 * y,
                        44 / nx - 3,
                        38 / ny - 3,
                        MINT if x + y == 1 and (x or nx == 1) else BLUE,
                        4,
                    )
            if n == "one":
                self.dot(24, 23, 6, AMBER)
        self.start("normal_to")
        self.style.sheet(self.i, VIOLET, [(2, 38), (14, 21), (46, 21), (34, 38)], 3)
        self.style.arrow(self.i, 24, 30, 2, BLUE, 3.5, 9)
        self.dot(24, 30, 4)
        self.start("shaded")
        self.cube(INDIGO)
        self.start("shaded_edges")
        self.cube(INDIGO)
        self.line("M5 16L24 27L43 16M24 27V42", AMBER, 3.5)
        for n in ["hidden_lines", "hidden_lines_visible", "wireframe", "transparency"]:
            self.start(n)
            if n == "transparency":
                self.i.elements.append('<g opacity=".48">')
                self.cube(MINT)
                self.i.elements.append("</g>")
                self.line("M4 16L24 5L44 16V32L24 43L4 32ZM4 16L24 27L44 16M24 27V43", BLUE, 3)
                self.line("M24 5V21L4 32M24 21L44 32", VIOLET, 2.5)
            else:
                self.line("M5 16L16 5H42V31L31 42H5V16H31V42M31 16L42 5", BLUE, 4)
                if n == "wireframe":
                    self.line("M16 5V31H42M16 31L5 42", INDIGO, 3.5)
                if n == "hidden_lines_visible":
                    self.line(
                        "M16 7V12M16 19V22M16 28V31H20M27 31H32M39 31H41M13 34L10 37", AMBER, 3.5
                    )
        self.start("sketch_relations")
        self.line("M5 35H35")
        self.points([6, 35, 35, 35])
        self.box(15, 4, 28, 21, INDIGO)
        self.line("M21 11H36M21 18H36", MINT, 3)
        self.start("before_after")
        self.box(4, 13, 21, 23, SLATE)
        self.i.elements.append('<g opacity=".85">')
        self.box(20, 5, 23, 36, BLUE)
        self.i.elements.append("</g>")
        self.line("M20 5V41", AMBER, 3)
        self.start("curvature_combs")
        self.line("M9 32L4 22M16 25L10 10M24 23V4M32 25L38 10M39 32L44 22", AMBER, 3.5)
        self.line("M4 22Q24 -13 44 22", MINT, 3)
        self.line("M5 40Q24 5 43 40")
        self.start("describe_part")
        self.shape([(4, 16), (12, 16), (24, 5), (24, 41), (12, 30), (4, 30)])
        self.line("M30 15Q38 23 30 31M37 8Q50 23 37 38", MINT, 4)
        self.start("display_quality")
        self.line("M5 38L9 18L19 7H33", BLUE)
        self.line("M33 7Q49 10 39 38", MINT)
        self.line("M5 38H40", INDIGO, 4)
        self.dot(33, 7, 4)
        self.start("hide_show")
        self.line("M35 16H42V23M42 31V40H35M26 40H19M13 39V34", VIOLET, 4)
        self.box(4, 6, 26, 22)
        self.eye(17, 17, 0.5)
        self.start("isolate")
        self.frame(AMBER)
        self.box(13, 12, 22, 22, MINT, 5)
        self.start("show_hovered")
        self.frame()
        self.cursor(18, 14, 0.78, AMBER)
        self.start("show_all_bodies")
        self.cube(BLUE, 6, 12, 10, 8)
        self.cube(MINT, 6, 35, 10, 8)
        self.eye(24, 34, 0.68)
        self.start("hide_reference")
        self.style.sheet(self.i, VIOLET, [(2, 32), (13, 14), (46, 14), (35, 32)], 3)
        self.line("M24 4V42", BLUE, 4)
        self.line("M6 41L42 5", CORAL, 5)
        self.start("show_planes")
        self.style.sheet(self.i, BLUE, [(2, 38), (13, 16), (46, 16), (35, 38)], 3)
        self.i.elements.append('<g opacity=".82">')
        self.style.sheet(self.i, VIOLET, [(2, 27), (13, 5), (46, 5), (35, 27)], 3)
        self.i.elements.append("</g>")
        self.start("show_origins")
        self.line("M24 24V5", BLUE)
        self.line("M24 24L42 36", CORAL)
        self.line("M24 24L6 36", MINT)
        self.dot(24, 24, 7)
        self.start("show_sketches")
        self.style.sheet(self.i, SLATE, [(1, 37), (13, 9), (47, 9), (35, 37)], 3)
        self.line("M9 30L20 18L28 27L40 14")
        self.points([9, 30, 40, 14], 4)
