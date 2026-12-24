"""Sketch drawings."""

from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE, VIOLET
from .sketch_view import SketchView


class Sketch(SketchView):
    """Draw the sketch group."""

    family = "sketch"

    def render(self) -> None:
        """Draw all sketch icons."""
        self.curve("line", "M8 38L40 7", [8, 38, 40, 7])
        self.curve("midpoint_line", "M6 40L42 6", [24, 23])
        self.curve("centerline", "M6 40L15 31M23 23l1 -1M32 14L41 5", [6, 40, 41, 5], w=4)
        self.curve("infinite_line", "M12 35L36 11")
        self.head(9.5, 37.5, 135, INDIGO, 10)
        self.head(38.5, 8.5, -45, INDIGO, 10)
        self.dot(24, 23, 6)
        self.curve("jog_line", "M4 35H18L30 11H44", [18, 35, 30, 11])
        self.curve("line_arc", "M6 39L20 19Q32 3 43 20", [6, 39, 20, 19, 43, 20])
        self.curve("corner_rectangle", "M8 10H40V36H8Z", [8, 36, 40, 10])
        self.curve("center_rectangle", "M6 9H42V37H6Z", [24, 23], "M6 9L42 37M6 37L42 9")
        for origin in ("corner", "center"):
            self.start(f"three_point_{origin}_rectangle")
            self.stroke(VIOLET, "M5 19L32 6L43 29L16 42Z", 4)
            if origin == "center":
                self.stroke(AMBER, "M16 24H32M24 16V32", 4)
            else:
                self.face(AMBER, "M2 15H10V23H2Z")
            self.face(AMBER, "M28 2H36V10H28Z M39 25H47V33H39Z")
        self.curve("parallelogram", "M5 37L16 9H43L32 37Z", [5, 37, 32, 37, 43, 9])
        self.curve("polygon", "M24 5L41 14V32L24 41L7 32V14Z", [24, 5], "M24 23V5")
        self.curve(
            "slot",
            "M16 11H32A12 12 0 0 1 32 35H16A12 12 0 0 1 16 11Z",
            [16, 23, 32, 23],
            "M16 23H32",
        )
        for n, pts, g in [
            ("circle", [24, 23], "M24 23L35 11"),
            ("two_point_circle", [8, 23, 40, 23], "M8 23H40"),
            ("perimeter_circle", [8, 23, 32, 9, 32, 37], ""),
            ("ellipse", [24, 23], "M24 23H42"),
            ("tangent_circle", [24, 38], "M3 38H45M9 5V42"),
        ]:
            self.start(n)
            if g:
                self.line(g, INDIGO, 3.6)
            if n == "ellipse":
                self.ring(r=19, h=11)
            elif n == "tangent_circle":
                self.ring(r=14, x=23, y=24)
                self.dot(9, 24, 4)
            else:
                self.ring()
            self.points(pts)
        self.curve("center_arc", "M9 7A31 31 0 0 1 40 38", [9, 7, 9, 38, 40, 38], "M9 7V38H40")
        self.curve("three_point_arc", "M6 33A18 20 0 0 1 42 33", [6, 33, 24, 13, 42, 33])
        self.curve("tangent_arc", "M17 37Q41 37 41 9", [17, 37, 41, 9], "M4 37H17", 6)
        self.curve(
            "partial_ellipse",
            "M5 27A19 14 0 1 1 38 36",
            [5, 27, 38, 36],
            "M5 27Q6 34 12 37M19 40H27",
        )
        self.curve("spline", "M6 35C14 -10 29 56 42 9", [6, 35, 23, 22, 42, 9])
        self.curve("blend_curve", "M13 38C32 38 37 29 37 12", [13, 38, 37, 12], "M3 38H13M37 12V3")
        self.curve("parabola", "M6 7Q24 74 42 7", [24, 25])
        self.curve("hyperbola", "M6 6Q28 23 6 40M42 6Q20 23 42 40", [17, 23, 31, 23])
        self.curve("conic", "M6 36Q24 -9 42 36", [6, 36, 24, 6, 42, 36], "M6 36L24 6L42 36")
        self.curve("equation_curve", "M4 25C12 -29 31 76 44 19", [], "M5 24H43M24 5V41")
        self.curve("turned_outline", "M6 37V9H20V21H42V37", [], "M4 37H12M19 37H29M36 37H44")
        self.start("point")
        self.line("M24 5V12M24 34V41M6 23H13M35 23H42")
        self.dot(24, 23, 8)
        self.start("select")
        self.cursor()
        for n in ["exit", "discard"]:
            self.start(n)
            self.box(5, 5, 22, 36, SLATE)
            self.line("M24 6H6V40H24", BLUE, 4)
            if n == "exit":
                self.line("M18 23H38", MINT, 6)
                self.head(39, 23, 0, MINT, 8)
            else:
                self.cross()
        self.start("text")
        self.tile()
        self.line("M9 34L20 11L30 34M14 25H26")
        self.line("M36 13V34", AMBER, 4)
        self.start("picture")
        self.box(3, 6, 41, 34, SLATE, 5)
        self.dot(15, 16, 5)
        self.shape([(5, 36), (17, 20), (23, 26), (33, 13), (43, 36)])
        for n in ["insert_svg", "insert_dxf"]:
            self.start(n)
            self.shape([(5, 3), (26, 3), (37, 14), (37, 41), (5, 41)], SLATE, 4)
            self.shape([(25, 3), (38, 15), (25, 15)], INDIGO)
            if n == "insert_svg":
                self.line("M15 36C21 12 36 47 42 21")
            else:
                self.line("M15 36V21H42V36ZM15 36L42 21", BLUE, 4)
            self.dot(15, 36, 4)
            self.dot(42, 21, 4)
        self.start("construction")
        self.stroke(VIOLET, "M6 40L16 30 M32 14L42 4", 5)
        self.stroke(AMBER, "M23 23L25 21", 5)
        for n in ["show_construction", "hide_construction"]:
            self.start(n)
            if n == "show_construction":
                self.style.sheet(self.i, SLATE, [(2, 30), (24, 18), (46, 30), (24, 42)], 3)

            self.line(
                "M6 40L13 33M21 25L27 19M35 11L41 5"
                if n != "show_construction"
                else "M5 24L14 19M22 15L28 12M36 8L42 5"
            )
            if n == "hide_construction":
                self.line("M7 6L41 40", CORAL, 6)
            else:
                self.dot(24, 14 if n == "show_construction" else 22)
        self.start("snap_options")
        self.line("M24 4V11M24 35V42M5 23H12M36 23H43")
        self.box(12, 11, 24, 24)
        self.dot(24, 23, 7)
        self.start("relations")
        for y, c in [(6, BLUE), (19, MINT), (32, VIOLET)]:
            self.line(f"M5 {y + 4}h7", INDIGO, 4)
            self.box(18, y, 25, 8, c)
        self.start("edit_plane")
        self.style.sheet(self.i, VIOLET, [(3, 18), (12, 4), (38, 4), (29, 18)], 2)
        self.style.sheet(self.i, BLUE, [(12, 40), (21, 26), (46, 26), (37, 40)], 2)
        self.line("M6 25Q6 32 14 33", AMBER, 4)
        self.head(15, 33, 15, AMBER, 5)
        for n in ["trim", "extend", "split", "cut_away"]:
            self.start(n)
            if n == "split":
                self.line("M6 39L18 27M30 19L42 7")
                self.points([18, 27, 30, 19], 5)
                self.line("M14 6L33 40", CORAL, 3)
            elif n == "cut_away":
                self.box(4, 10, 23, 27)
                self.line("M28 4V42", CORAL)
                self.line("M36 10H42V37H36", SLATE, 4)
            elif n == "trim":
                self.stroke(VIOLET, "M5 42L27 20 M5 20H43", 5)
                self.stroke(CORAL, "M33 14L43 4", 5)
            else:
                self.line("M41 5V41", INDIGO, 4)
                self.line("M5 24H19")
                self.line("M19 24H34", MINT)
                self.head(34, 24, 0, MINT)
                self.dot(18, 24, 4)
        for n, d in [("fillet", "M8 15Q8 38 31 38"), ("chamfer", "M8 15L31 38")]:
            self.start(n)
            self.line("M8 5V15M31 38H43", BLUE, 6)
            self.line(d, MINT, 6)
            self.points([8, 15, 31, 38], 4)
        self.start("offset")
        self.line("M5 29H16Q28 29 28 17V5")
        self.line("M5 40H19Q40 40 40 19V5", MINT)
        for n in ["mirror", "dynamic_mirror"]:
            self.start(n)
            self.line("M24 4V13M24 19V27M24 33V42", VIOLET, 3)
            self.shape([(2, 19), (18, 6), (18, 38)])
            self.shape([(46, 19), (30, 6), (30, 38)], MINT)
            if n == "dynamic_mirror":
                self.line("M8 40Q22 25 38 38", AMBER, 4)
                self.head(38, 38, 35, AMBER, 6)
        self.start("linear_pattern")
        for x, c in [(3, BLUE), (18, MINT), (33, MINT)]:
            self.box(x, 12, 12, 15, c)
        self.line("M7 36H36", AMBER, 4)
        self.head(38, 36, 0, AMBER, 6)
        self.start("circular_pattern")
        self.ring(24, 24, 15, INDIGO, 3)
        for angle in range(0, 360, 120):
            self.i.elements.append(f'<g transform="rotate({angle} 24 24)">')
            self.face(MINT if angle else BLUE, "M17 3H31V8H23V15H17Z", "14")
            self.i.elements.append("</g>")
        self.dot(24, 24, 3)
        for n in ["convert", "close_to_model", "intersection_curves", "silhouette"]:
            self.start(n)
            if n == "intersection_curves":
                self.style.tube(self.i, BLUE, 24, 10, 12, 5, 26)
                self.ring(24, 23, 20, AMBER, 4, 7)
            elif n == "close_to_model":
                self.line("M6 6V39H42V6", INDIGO)
                self.line("M12 38V17H36V38")
                self.points([12, 38, 36, 38], 4)
            else:
                self.style.solid(self.i, BLUE, 11, 11, -16, 0, 23, 16)
                if n == "convert":
                    self.line("M5 17V32L23 42", AMBER, 4)
                    self.check()
                else:
                    self.line("M4 16L23 5L42 16V32L23 43L4 32Z", AMBER, 4)
        for n in [
            "move_entities",
            "copy_entities",
            "rotate_entities",
            "scale_entities",
            "stretch_entities",
        ]:
            self.start(n)
            if n == "move_entities" or n == "copy_entities":
                if n == "copy_entities":
                    self.box(4, 23, 18, 17)
                else:
                    self.line("M5 28V23H10M5 35V40H10M17 40H22V35", BLUE, 3)
                self.box(25, 5, 18, 17, MINT)
                self.line("M15 31L30 16", AMBER, 4)
                self.head(29, 17, -45, AMBER, 6)
            elif n == "rotate_entities":
                self.box(4, 29, 27, 11)
                self.shape([(5, 29), (20, 6), (30, 13), (15, 36)], MINT)
                self.line("M42 30Q43 17 34 12", AMBER, 4)
                self.head(34, 12, 210, AMBER, 5)
                self.dot(10, 34, 4)
            elif n == "scale_entities":
                self.line("M5 41V6H41V41Z", MINT, 4)
                self.box(5, 24, 17, 17)
                self.line("M18 28L33 14", AMBER)
                self.head(33, 14, -45, AMBER, 6)
            else:
                self.line("M24 13H5V34H24")
                self.line("M24 13H42V34H24", MINT)
                self.line("M24 7V41", AMBER, 4)
        for n in ["insert_spline_point", "fit_spline", "simplify_spline"]:
            self.start(n)
            if n == "fit_spline":
                self.stroke(INDIGO, "M4 38L12 9L34 35L44 6", 2.5)
                self.stroke(VIOLET, "M4 38C13 -32 34 78 44 6", 5)
                self.face(AMBER, "M8 5H16V13H8Z M30 31H38V39H30Z")
            elif n == "insert_spline_point":
                self.line("M5 36Q12 6 24 19T43 7")
                self.dot(24, 19)
                self.plus()
            else:
                self.line("M6 32Q24 -16 42 32")
                self.points([6, 32, 42, 32])
                self.line("M17 35H31", CORAL)
        for n in ["check_sketch", "repair_sketch", "fully_define"]:
            self.start(n)
            self.line("M6 37V9H34V26M6 37H19")
            if n == "check_sketch":
                self.lens(28, 27, 10)
            elif n == "repair_sketch":
                self.line("M17 39L36 20", AMBER, 7)
                self.line("M32 13L29 22L37 27L44 21", AMBER)
            else:
                self.line("M6 5H34M40 10V36", INDIGO, 3)
                self.check()
        for n in ["dimension", "baseline_dimension", "ordinate_dimension"]:
            self.start(n)
            if n == "dimension":
                self.line("M5 9V37M43 9V37", BLUE, 4)
                self.line("M10 23H38", AMBER, 4)
                self.head(13, 23, 180, AMBER, 6)
                self.head(35, 23, 0, AMBER, 6)
            elif n == "baseline_dimension":
                self.line("M6 5V41M6 10H19M6 23H30M6 36H41", BLUE, 4)
                self.points([19, 10, 30, 23, 41, 36], 4)
            else:
                self.line("M7 7V38H43M23 38V19M39 38V5", BLUE, 4)
                self.dot(7, 38)
                self.points([23, 19, 39, 5], 4, MINT)
