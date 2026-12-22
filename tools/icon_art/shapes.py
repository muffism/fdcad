"""SVG paths, gradients and isometric projection on a 48 unit grid."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

type Point = tuple[float, float]
type Points = Sequence[Point]
type Stops = Sequence[tuple[float, str, float]]


class Outline(str):
    """Keep the vertices for lighting the edges in Classic."""

    pts: Points


class Icon:
    """Collect SVG definitions and painted elements in drawing order."""

    def __init__(self) -> None:
        self.definitions: list[str] = []
        self.elements: list[str] = []

    def grad(self, stops: Sequence[str], p: Point, q: Point, o: float = 1) -> str:
        """Define a linear gradient and return its paint reference."""
        n = f"g{len(self.definitions)}"
        st = "".join(
            (
                f'<stop offset="{i / (len(stops) - 1):.3f}" stop-color="{c}"/>'
                for i, c in enumerate(stops)
            )
        )
        self.definitions.append(
            f'<linearGradient id="{n}" gradientUnits="userSpaceOnUse" x1="{p[0]:.2f}" '
            f'y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}">{st}</linearGradient>'
        )
        return f"url(#{n})"

    def path(
        self, d: str, fill: str = "none", line: str | None = None, w: float = 1.15, o: float = 1
    ) -> None:
        """Append a filled or stroked SVG path."""
        self.elements.append(
            f'<path d="{d}" fill="{fill}"'
            + (
                f' stroke="{line}" stroke-width="{w}" stroke-linejoin="round" '
                'stroke-linecap="round"'
                if line
                else ""
            )
            + (f' opacity="{o}"' if o < 1 else "")
            + "/>"
        )

    def poly(
        self, p: Points, fill: str, line: str | None = None, w: float = 1.15, o: float = 1
    ) -> None:
        """Draw a closed polygon."""
        self.path("M" + " L".join((f"{x:.2f} {y:.2f}" for x, y in p)) + " Z", fill, line, w, o)

    def line(self, p: Points, c: str, w: float = 1, o: float = 1) -> None:
        """Draw a stroke through the supplied points."""
        self.path("M" + " L".join((f"{x:.2f} {y:.2f}" for x, y in p)), "none", c, w, o)

    def ell(
        self,
        x: float,
        y: float,
        rx: float,
        ry: float,
        fill: str,
        line: str | None = None,
        w: float = 1.15,
        o: float = 1,
    ) -> None:
        """Append an ellipse with optional outline."""
        self.elements.append(
            f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}"'
            + (f' stroke="{line}" stroke-width="{w}"' if line else "")
            + (f' opacity="{o}"' if o < 1 else "")
            + "/>"
        )

    def shadow(self, x: float = 25, y: float = 42.5, rx: float = 22.5, ry: float = 5) -> None:
        """Lay a radial shadow under the part."""
        self.ell(
            x,
            y,
            rx,
            ry,
            rad(self, [(0, "#04102E", 0.62), (0.55, "#04102E", 0.32), (1, "#04102E", 0)]),
        )

    def svg(self) -> str:
        """Serialize the drawing on its 48 unit grid."""
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
            f"<defs>{''.join(self.definitions)}</defs>{''.join(self.elements)}</svg>"
        )


def pr(cx: float, cy: float) -> Callable[..., Point]:
    """Return an isometric projection centred at the given origin."""
    return lambda x, y, z=0: (cx + (x - y) * 0.866, cy + (x + y) * 0.5 - z)


def rad(i: Icon, stops: Stops, x: str = "50%", y: str = "50%", r: str = "50%") -> str:
    """Define a radial gradient with individual stop opacities."""
    n = f"g{len(i.definitions)}"
    i.definitions.append(
        f'<radialGradient id="{n}" cx="{x}" cy="{y}" r="{r}">'
        + "".join(
            (f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        )
        + "</radialGradient>"
    )
    return f"url(#{n})"


def rp(p: Points, r: float) -> Outline:
    """Round polygon corners without running past adjacent midpoints."""
    p = [q for k, q in enumerate(p) if math.dist(q, p[k - 1]) > 0.05]
    o: list[str] = []
    n = len(p)
    for k in range(n):
        a, b, c = (p[k - 1], p[k], p[(k + 1) % n])
        la = math.dist(a, b)
        lc = math.dist(b, c)
        ra = min(r, la / 2.05)
        rc = min(r, lc / 2.05)
        s = (b[0] + (a[0] - b[0]) * ra / la, b[1] + (a[1] - b[1]) * ra / la)
        e = (b[0] + (c[0] - b[0]) * rc / lc, b[1] + (c[1] - b[1]) * rc / lc)
        o.append(
            ("L" if o else "M")
            + f"{s[0]:.2f} {s[1]:.2f} Q{b[0]:.2f} {b[1]:.2f} {e[0]:.2f} {e[1]:.2f}"
        )
    t = Outline(" ".join(o) + " Z")
    t.pts = p
    return t


def fade(i: Icon, stops: Stops, p: Point, q: Point) -> str:
    """Define a gradient with varying opacity."""
    n = f"g{len(i.definitions)}"
    i.definitions.append(
        f'<linearGradient id="{n}" gradientUnits="userSpaceOnUse" x1="{p[0]:.2f}" '
        f'y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}">'
        + "".join(
            (f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        )
        + "</linearGradient>"
    )
    return f"url(#{n})"


def shr(p: Points, k: float) -> list[Point]:
    """Scale points about their centroid."""
    x = sum((a for a, _ in p)) / len(p)
    y = sum((b for _, b in p)) / len(p)
    return [(x + (a - x) * k, y + (b - y) * k) for a, b in p]
