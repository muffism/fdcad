"""Drawings of the tools that edit the faces and edges of a finished solid."""

from __future__ import annotations

import math

from .features import Features
from .group import AMBER, BLUE, CORAL, INDIGO, MINT
from .shapes import pr


class Direct(Features):
    """Draw the direct editing features on one block, seen from the usual angle."""

    def render(self) -> None:
        """Draw all six."""
        self._heal_edges()
        self._parting_line()
        self._push_pull()
        self._remove_fillets()
        self._replace_face()
        self._split_line()

    def _heal_edges(self) -> None:
        """The top edge is joined on the left and still gapes on the right."""
        self.start("heal_edges")
        self.facet(BLUE, "23", (1.5, 22), (23, 33), (23, 47), (1.5, 36))
        self.facet(BLUE, "45", (23, 33), (45, 24), (45, 36), (23, 47))
        self.i.path("M23 33L10 26L24 14L45 24Z", "#1B2C6B")
        self.facet(BLUE, "01", (1.5, 22), (23.5, 9.5), (45, 13), (23, 31.5))
        self.stroke(MINT, "M3.6 22.8L23 32.7", 5.4, 3)
        self.arr(37, 0.8, 16)

    def _parting_line(self) -> None:
        """Both halves taper away from a line round the widest place."""
        self.start("parting_line")
        self.facet(BLUE, "23", (2, 24), (11, 9), (24, 16), (24, 36))
        self.facet(BLUE, "45", (46, 24), (37, 9), (24, 16), (24, 36))
        self.facet(BLUE, "01", (11, 9), (24, 2.5), (37, 9), (24, 16))
        self.facet(INDIGO, "23", (2, 24), (24, 35), (24, 47), (11, 39))
        self.facet(INDIGO, "45", (46, 24), (24, 35), (24, 47), (37, 39))
        self.stroke(AMBER, "M3.6 24.8L24 35.5L44.4 24.8", 5, 3)

    def _push_pull(self) -> None:
        """One half of the face is pulled up, the other pushed in."""
        self.start("push_pull")
        self.style.solid(self.i, BLUE, 6.7, 13.4, -11, 0, 18.2, 19.2, 1)
        self.style.solid(self.i, MINT, 6.7, 13.4, 0, 8, 18.2, 19.2, 1)
        self.style.solid(self.i, BLUE, 6.7, 13.4, -11, -5, 29.8, 25.9, 1)
        project = pr(29.8, 30.9)
        self.facet(
            CORAL,
            "13",
            project(-6.7, -13.4),
            project(6.7, -13.4),
            project(6.7, 13.4),
            project(-6.7, 13.4),
        )

    def _remove_fillets(self) -> None:
        """The round goes and the sharp edge comes back."""
        self.start("remove_fillets")
        project = pr(24, 24.5)
        a, top, r = 13.6, 7.0, 13.0
        self.style.solid(self.i, BLUE, a, a, -9, top, 24, 24.5, 0.6)
        arc = [
            (a - r + r * math.sin(t * math.pi / 16), top - r + r * math.cos(t * math.pi / 16))
            for t in range(9)
        ]
        corner = [(a, top)]
        front = [project(a, *q) for q in (*arc, *corner)]
        self.facet(
            MINT,
            "01",
            project(-a, a - r, top),
            project(a, a - r, top),
            project(a, a, top),
            project(-a, a, top),
            r=0.8,
        )
        self.facet(
            MINT,
            "23",
            project(-a, a, top),
            project(a, a, top),
            project(a, a, top - r),
            project(-a, a, top - r),
            r=0.8,
        )
        self.facet(MINT, "45", *front, r=0.4)
        self.stroke(CORAL, "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in front[:-1]), 4, 3)

    def _replace_face(self) -> None:
        """The uneven old face comes off and a flat one takes its place."""
        self.start("replace_face")
        self.style.solid(self.i, BLUE, 13.2, 13.2, -8, 0, 24, 26, 2)
        self.facet(MINT, "02", (2, 26), (24, 13.5), (46, 26), (24, 38.5), r=2)
        self.face(
            CORAL, "M2 14C8 5 15 11 23 1C32 7 38 3 46 11C38 13 33 22 25 19C17 17 12 20 2 14Z", "13"
        )
        self.stroke(CORAL, "M2 14C12 20 17 17 25 19C33 22 38 13 46 11", 2.4, 5)

    def _split_line(self) -> None:
        """One face becomes two; the solid stays as it was."""
        self.start("split_line")
        self.style.solid(self.i, BLUE, 13.6, 13.6, -16, 0, 24, 17, 2)
        self.face(INDIGO, "M13 24.4C24 20 22 13 35 10.6L46.6 17.5L24 30.4Z", "13")
        self.face(INDIGO, "M13 24.4L24 30.4V46L13 39.6Z", "24")
        self.stroke(AMBER, "M35 10.6C22 13 24 20 13 24.4V39", 3.6, 3)
