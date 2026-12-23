"""Relation drawings."""

from .group import AMBER, BLUE, INDIGO, MINT, VIOLET
from .sketch_view import SketchView


class Relation(SketchView):
    """Draw the relation group."""

    family = "relation"

    def render(self) -> None:
        """Draw all relation icons."""
        for n, d in [("horizontal", "M7 23H41"), ("vertical", "M24 6V40")]:
            self.start(n)
            self.line(d, BLUE, 6)
            self.points([7, 23, 41, 23] if n == "horizontal" else [24, 6, 24, 40])
        for n, d, e in [
            ("parallel", "M5 31L27 8", "M20 39L42 16"),
            ("collinear", "M5 38L19 27", "M28 20L42 9"),
            ("equal", "M8 15H40", "M8 31H40"),
            ("length_difference", "M5 12H43M5 33H21", "M29 33H43"),
            ("length_ratio", "M5 12H37M5 33H19", "M28 40L41 24"),
            ("equal_angle", "M20 34H4L19 13", "M43 34H27L42 13"),
            ("equal_distance", "M7 6H41M7 40H41", "M24 12V34"),
            ("offset", "M5 17Q24 1 43 17", "M5 37Q24 21 43 37"),
            ("perpendicular", "M5 37H43M16 37V6", "M16 22H31V37"),
        ]:
            self.start(n)
            if n == "offset":
                self.line("M24 9V29", AMBER, 4)
            self.line(d)
            self.line(e, MINT if n != "perpendicular" else AMBER)
            if n == "equal_distance":
                self.dot(24, 23)
        self.start("fixed")
        self.line("M6 26H42M12 26L6 39M25 26L19 39M38 26L32 39M24 26V9")
        self.dot(24, 9, 7)
        self.start("symmetric")
        self.line("M24 5V13M24 20V26M24 33V41", VIOLET, 3)
        self.line("M9 10V36")
        self.line("M39 10V36", MINT)
        self.points([9, 23, 39, 23])
        self.start("tangent")
        self.ring(24, 28, 13)
        self.line("M4 14H44", MINT)
        self.dot(24, 14)
        self.start("concentric")
        self.ring(r=18, w=4.5)
        self.ring(r=8, c=AMBER, w=5)
        self.start("coradial")
        self.line("M7 23A17 17 0 0 1 41 23")
        self.line("M7 23A17 17 0 0 0 24 40", MINT)
        self.line("M24 23L36 11", AMBER, 4)
        self.dot(24, 23)
        for n, d, e in [
            ("coincident", "M5 36L24 20", "M43 36L24 20"),
            ("merge", "M5 11L15 23L5 35", "M43 11L33 23L43 35"),
            ("intersection", "M6 37L42 9", "M6 9L42 37"),
            ("midpoint", "M5 23H43M5 16V30M43 16V30", "M14 10V15M34 10V15"),
            ("on_segment", "M5 23H43", "M5 14V32M43 14V32"),
        ]:
            self.start(n)
            self.line(d)
            self.line(e, MINT)
            if n == "coincident":
                self.ring(24, 20, 11, INDIGO, 4)
            self.dot(32 if n == "on_segment" else 24, 20 if n == "coincident" else 23, 6)
