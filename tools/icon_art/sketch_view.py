"""Shared sketch and view drawings."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .group import AMBER, BLUE, CORAL, INDIGO, MINT, SLATE, Group
from .shapes import Points


class SketchView(Group):
    """Shared primitives for sketches, relations, tree items and views."""

    family: str

    def start(self, name: str) -> None:
        """Open a new icon with the group shadow."""
        self.begin(self.family + "." + name)
        self.style.glow(self.i, 24, 42, 21, 5, self.style.M[BLUE][6], 0.27)

    def line(self, d: str, c: str = BLUE, w: float = 5) -> None:
        """Draw a stroke through the supplied points."""
        m = self.style.M[c]
        self.i.elements.append('<g transform="translate(0.45 1.45)">')
        self.i.path(d, "none", m[5], w)
        self.i.elements.append("</g>")
        self.i.path(d, "none", self.i.grad([m[1], m[2], m[3]], (15, 3), (32, 39)), w)

    def dot(self, x: float, y: float, r: float = 5, c: str = AMBER) -> None:
        """Draw a highlighted point."""
        m = self.style.M[c]
        self.style.glow(self.i, x, y + 2, r * 1.6, r * 1.3, m[6], 0.45)
        self.i.ell(x + 0.25, y + 1, r, r, m[5])
        self.i.ell(
            x, y, r, r, self.i.grad([m[0], m[2], m[3]], (x - r * 0.5, y - r), (x + r * 0.45, y + r))
        )

    def points(self, coords: Sequence[float], r: float = 5, c: str = AMBER) -> None:
        """Mark successive coordinate pairs."""
        for x, y in zip(coords[::2], coords[1::2], strict=True):
            self.dot(x, y, r, c)

    def ring(
        self,
        x: float = 24,
        y: float = 23,
        r: float = 16,
        c: str = BLUE,
        w: float = 5,
        h: float | None = None,
    ) -> None:
        """Draw a circular or elliptical outline."""
        h = h or r
        self.line(f"M{x - r} {y}a{r} {h} 0 1 0 {2 * r} 0a{r} {h} 0 1 0 {-2 * r} 0Z", c, w)

    def shape(self, p: Points, c: str = BLUE, r: float = 2) -> None:
        """Round and shade a polygon."""
        self.style.poly(self.i, p, c, r)

    def box(self, x: float, y: float, w: float, h: float, c: str = BLUE, r: float = 3) -> None:
        """Draw a rectangular outline."""
        self.shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c, r)

    def curve(
        self, n: str, d: str, pts: Sequence[float] = (), guide: str = "", w: float = 5
    ) -> None:
        """Draw a sketch curve, its guides and defining points."""
        self.start(n)
        if guide:
            self.line(guide, INDIGO, 2.1)
        if d:
            self.line(d, BLUE, w)
        self.points(pts)

    def badge(self, d: str, c: str = MINT, w: float = 5) -> None:
        """Overlay a command mark."""
        self.line(d, c, w)

    def cross(self) -> None:
        """Draw a removal mark."""
        self.badge("M28 23L42 38M42 23L28 38", CORAL)

    def check(self) -> None:
        """Draw a confirmation tick."""
        self.badge("M23 32L30 39L44 22", MINT, 6)

    def plus(self) -> None:
        """Draw an addition mark."""
        self.badge("M34 21V41M24 31H44")

    def head(self, x: float, y: float, angle: float, c: str = AMBER, r: float = 7) -> None:
        """Place a rotated arrowhead."""
        a = math.radians(angle)
        self.shape(
            [
                (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
                for u, v in [(r, 0), (-r * 0.65, r), (-r * 0.65, -r)]
            ],
            c,
            1.6,
        )

    def lens(self, x: float = 20, y: float = 19, r: float = 13) -> None:
        """Draw a magnifying glass."""
        self.line(f"M{x + r * 0.65} {y + r * 0.65}L42 41", INDIGO, 7)
        self.i.ell(x, y, r, r, "#A6DFFF", o=0.6)
        self.ring(x, y, r, BLUE, 5)

    def cursor(self, x: float = 9, y: float = 4, s: float = 1, c: str = BLUE) -> None:
        """Draw a selection pointer."""
        self.shape(
            [
                (x + u * s, y + v * s)
                for u, v in [(0, 0), (32, 22), (19, 24), (27, 36), (18, 40), (11, 27), (1, 36)]
            ],
            c,
        )

    def tile(self) -> None:
        """Draw a sketch tile."""
        self.style.sheet(self.i, SLATE, [(3, 39), (5, 5), (43, 5), (41, 39)], 4)

    def cube(
        self, c: str = BLUE, size: float = 11.5, x: float = 24, y: float = 16, h: float = 16
    ) -> None:
        """Draw an isometric block."""
        self.style.solid(self.i, c, size, size, -h, 0, x, y, 2.8)

    def folder(self) -> None:
        """Draw a folder in the feature tree."""
        self.shape([(3, 34), (3, 7), (18, 7), (23, 12), (43, 12), (43, 34)], INDIGO, 3)
        self.shape([(3, 39), (6, 17), (46, 17), (42, 39)], AMBER, 3)

    def axes(self) -> None:
        """Draw three coordinate axes."""
        self.line("M17 29V6", BLUE, 4)
        self.line("M17 29H42", CORAL, 4)
        self.line("M17 29L6 41", MINT, 4)
        self.head(17, 7, -90, BLUE, 5)
        self.head(41, 29, 0, CORAL, 5)
        self.dot(17, 29, 5, AMBER)

    def graph(self) -> None:
        """Connect graph nodes."""
        self.stroke(INDIGO, "M13 10H22V36H13M22 23H34", 4)
        self.box(3, 4, 13, 12, BLUE, 1)
        self.box(3, 30, 13, 12, BLUE, 1)
        self.box(30, 16, 15, 14, MINT, 1)

    def frame(self, c: str = INDIGO) -> None:
        """Mark the four corners of a view."""
        self.line("M4 14V5H13M35 5H44V14M44 32V41H35M13 41H4V32", c, 3.8)

    def eye(self, x: float = 24, y: float = 23, k: float = 1) -> None:
        """Draw a visibility symbol."""
        self.i.elements.append(f'<g transform="translate({x} {y}) scale({k}) translate(-24 -23)">')
        d = "M2 23Q24 -7 46 23Q24 53 2 23Z"
        self.i.path(
            d, self.i.grad([self.style.M[SLATE][0], self.style.M[SLATE][2]], (24, 8), (24, 37))
        )
        self.line(d, BLUE, 3.5)
        self.dot(24, 23, 10, MINT)
        self.dot(24, 23, 5, INDIGO)
        self.i.elements.append("</g>")

    def monitor(self) -> None:
        """Draw a screen and stand."""
        self.box(3, 5, 41, 29, INDIGO, 4)
        self.box(6, 7, 35, 23, SLATE)
        self.box(19, 34, 10, 5, BLUE)
        self.box(12, 38, 24, 4, BLUE)
