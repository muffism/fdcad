"""Tree drawings."""

from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE
from .sketch_view import SketchView


class Tree(SketchView):
    """Draw the tree group."""

    family = "tree"

    def render(self) -> None:
        """Draw all tree icons."""
        self.start("body")
        self.cube()
        self.start("part")
        self.cube(INDIGO)
        self.style.solid(self.i, MINT, 6, 6, 0, 9, 24, 17)
        self.start("folder")
        self.folder()
        self.start("solid_bodies")
        self.folder()
        self.cube(BLUE, 7, 31, 26, 10)
        self.start("origin")
        self.axes()
        self.start("sketch")
        self.style.sheet(self.i, SLATE, [(2, 37), (13, 9), (46, 9), (35, 37)], 3)
        self.line("M12 30L18 16H36L30 30Z", BLUE, 4)
        self.dot(12, 30, 4)
        self.start("material")
        self.face(BLUE, "M3 15L21 5H45L27 15Z", "01")
        self.face(BLUE, "M27 15L45 5V32L27 42Z", "35")
        self.face(BLUE, "M3 15H27V42H3Z", "12")
        self.stroke(BLUE, "M5 25L13 17M5 35L23 17M10 40L25 25M20 40L25 35", 3, 5)
        self.start("find")
        self.lens()
        self.line("M13 15H27M13 23H22", INDIGO, 3.5)
        self.start("flat")
        self.line("M17 10H42M17 23H42M17 36H42")
        self.points([7, 10, 7, 23, 7, 36], 4)
        self.start("link")
        self.line("M19 17L28 8A9 9 0 0 1 41 21L32 30", BLUE, 6)
        self.line("M29 29L20 38A9 9 0 0 1 7 25L16 16", MINT, 6)
        self.line("M17 30L31 16", AMBER, 5)
        self.start("graph")
        self.graph()
        self.start("graph_body")
        self.stroke(INDIGO, "M12 10H31V24", 4)
        self.box(3, 4, 14, 12, BLUE, 1)
        self.cube(MINT, 9, 30, 24, 12)
        self.start("rollback")
        self.box(4, 17, 39, 12)
        self.head(24, 9, 90, AMBER, 6)
        self.head(24, 37, -90, AMBER, 6)
        self.start("collapse_all")
        self.line("M6 7H42M6 17H42")
        self.line("M12 39L24 27L36 39", AMBER, 6)
        for n in ["roll_back", "roll_forward", "roll_previous", "roll_end"]:
            self.start(n)
            self.line("M6 6H42", INDIGO, 4)
            self.line("M6 40H42", BLUE, 5)
            if n == "roll_back":
                self.style.arrow(self.i, 24, 32, 12, AMBER, 3, 8)
            elif n == "roll_forward":
                self.style.arrow(self.i, 24, 13, 33, MINT, 3, 8)
            elif n == "roll_previous":
                self.line("M32 32A10 10 0 1 0 15 24", AMBER)
                self.head(15, 26, 70, AMBER, 7)
            else:
                self.line("M6 15H42M6 24H42", BLUE, 4)
                self.line("M24 27V34", MINT, 4)
        for n in ["purge_unused", "delete_below_bar", "remove_history"]:
            self.start(n)
            if n == "delete_below_bar":
                self.line("M6 5H36M6 13H36", BLUE, 4)
                self.line("M4 21H44", AMBER, 4)
                self.line("M6 30H17M6 39H17", SLATE, 4)
            elif n == "purge_unused":
                self.line("M6 6H40M6 16H31M6 26H17M6 36H17")
            else:
                self.line("M6 6H34M6 16H18M6 26H12M6 36H12", SLATE, 4)
                self.cube(BLUE, 8, 31, 21, 12)
            if n != "remove_history":
                self.cross()
        self.start("error_mark")
        self.dot(24, 23, 21, CORAL)
        self.line("M16 15L32 31M16 31L32 15", SLATE, 5)
        self.start("warning_mark")
        self.shape([(24, 1), (47, 42), (1, 42)], "yellow", 4)
        self.i.path("M24 15V25", "none", "#3B347A", 5.5)
        self.i.ell(24, 34, 3, 3, "#3B347A")
