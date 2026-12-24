"""Shared command marks."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from . import classic
from .group import AMBER, BLUE, INDIGO, MINT, SLATE, VIOLET, Group
from .shapes import Icon as Base


class Commands(Group):
    """Draw commands."""

    def group(self, x: float, y: float, k: float = 1, angle: float = 0) -> None:
        """Open a transform about the centre of a command mark."""
        self.i.elements.append(
            f'<g transform="translate({x} {y}) rotate({angle}) scale({k}) translate(-24 -24)">'
        )

    def end(self) -> None:
        """Close the current transform."""
        self.i.elements.append("</g>")

    def shape(self, c: str, *coords: float, r: float = 2) -> None:
        """Round and shade a polygon."""
        self.style.poly(
            self.i, list(zip(coords[::2], coords[1::2], strict=True)), c, r, sh=(0.55, 1.65)
        )

    def rect(self, c: str, x: float, y: float, w: float, h: float, r: float = 3) -> None:
        """Draw a rectangle with rounded corners."""
        self.shape(c, x, y, x + w, y, x + w, y + h, x, y + h, r=r)

    def dot(self, c: str, x: float, y: float, r: float, h: float | None = None) -> None:
        """Draw a highlighted point."""
        h = h or r
        self.i.ell(x + 0.45, y + 1.5, r, h, self.style.M[c][5])
        self.i.ell(
            x,
            y,
            r,
            h,
            self.i.grad(self.style.M[c][1:5], (x - r * 0.45, y - h), (x + r * 0.4, y + h)),
        )

    def line(self, c: str, d: str, w: float = 5) -> None:
        """Draw a stroke through the supplied points."""
        self.i.elements.append('<g transform="translate(.45 1.4)">')
        self.i.path(d, "none", self.style.M[c][5], w)
        self.end()
        self.i.path(d, "none", self.i.grad(self.style.M[c][1:4], (14, 5), (31, 39)), w)

    def cube(self, c: str = BLUE, x: float = 24, y: float = 24, k: float = 1) -> None:
        """Draw an isometric block."""
        self.style.solid(self.i, c, 12 * k, 12 * k, -9 * k, 9 * k, x, y, 3 * k)

    def mark(
        self, t: str, x: float = 35, y: float = 33, k: float = 0.54, c: str = MINT, angle: float = 0
    ) -> None:
        """Place a named mark at the given scale and rotation."""
        self.group(x, y, k, angle)
        if t == "plus":
            self.line(c, "M24 6V41 M6 23H42", 10)
        elif t == "x":
            self.line(c, "M9 8L39 38 M39 8L9 38", 9)
        elif t == "ok":
            self.line(MINT, "M5 24L17 36L43 9", 9)
        elif t == "pen":
            self.shape(AMBER, 5, 30, 32, 3, 44, 15, 17, 42, 4, 44)
            self.shape(INDIGO, 5, 30, 17, 42, 3, 44)
            self.line(VIOLET, "M33 5L42 14", 7)
        elif t == "eye":
            self.i.path(
                "M1 23Q24 -11 47 23Q24 58 1 23",
                self.i.grad(self.style.M[SLATE if c == SLATE else BLUE][1:4], (22, 7), (26, 41)),
            )
            self.dot(INDIGO, 24, 23, 10)
        elif t == "page":
            self.shape(c, 6, 2, 30, 2, 41, 13, 41, 43, 6, 43, r=4)
            self.shape(SLATE, 25, 2, 41, 18, 25, 18, r=1)
        elif t == "undo":
            self.i.path(
                "M14 10H27Q50 11 43 32Q40 42 20 40Q36 35 34 27Q33 21 25 21H15V31L1 16L15 1Z",
                self.i.grad(self.style.M[c][1:5], (7, 3), (31, 39)),
            )
        elif t == "box":
            self.cube(c)
        elif t == "pause":
            for a in (8, 28):
                self.rect(c, a, 5, 12, 36)
        elif t == "bolt":
            self.shape(AMBER, 25, 2, 42, 2, 29, 18, 43, 18, 10, 46, 19, 27, 5, 27)
        elif t == "drop":
            self.i.path(
                "M24 1C20 9 6 20 6 29A18 17 0 0 0 42 29C42 20 29 8 24 1",
                self.i.grad(self.style.M[c][1:6], (15, 9), (32, 44)),
            )
        elif t == "play":
            self.shape(c, 9, 3, 45, 23, 9, 43, r=5)
        elif t == "clock":
            self.dot(INDIGO, 24, 23, 22)
            self.line(SLATE, "M24 9V24L34 30", 5)
        elif t == "glass":
            self.line(INDIGO, "M30 30L43 43", 10)
            self.dot(MINT, 18, 18, 18)
            self.dot(BLUE, 18, 18, 12)
        elif t == "star":
            self.shape(
                AMBER, 24, 1, 31, 15, 47, 17, 35, 29, 38, 45, 24, 37, 10, 45, 13, 29, 1, 17, 17, 15
            )
        elif t == "arc":
            self.line(c, "M42 24A18 18 0 1 1 33 7", 7)
            self.shape(c, 38, 0, 42, 17, 24, 14)
        else:
            self.shape(c, 18, 3, 30, 3, 30, 24, 43, 24, 24, 45, 5, 24, 18, 24)
        self.end()

    def rows(self, c: str = BLUE) -> None:
        """Draw rows on a document."""
        self.line(c, "M12 13H33 M12 23H28 M12 33H21", 4)

    def tray(self, x: float = 24, y: float = 24, k: float = 1) -> None:
        """Draw the save tray and arrow."""
        self.group(x, y, k)
        self.rect(INDIGO, 3, 28, 41, 14)
        self.shape(BLUE, 2, 24, 10, 24, 10, 33, 37, 33, 37, 24, 45, 24, 45, 43, 2, 43)
        self.mark("down", 24, 16, 0.72, MINT)
        self.end()

    def grid(self, cs: Sequence[str]) -> None:
        """Place four coloured tiles in a square."""
        for j, c in enumerate(cs):
            self.rect(c, 4 + j % 2 * 22, 3 + j // 2 * 22, 18, 18, 4)

    def draw(self, family: str, name: str, paint: Callable[[Commands, str], None]) -> Base:
        """Give each command a fresh drawing and its palette."""
        self.family = family
        self.begin(family + "." + name)
        if family == "ui" and name == "close_tab" and self.style is not classic:
            self.i.path("M10 10L38 38M38 10L10 38", "none", "#858585", 3.6)
        else:
            self.style.glow(self.i, 24, 42, 22, 5.5)
            paint(self, name)
        return self.i
