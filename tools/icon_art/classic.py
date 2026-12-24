"""Outline and bevel the shared paths using the Classic palette."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from typing import Concatenate

from . import gloss
from .gloss import C as C
from .gloss import fade as vfade
from .gloss import lerp
from .gloss import mirror as mirror
from .gloss import plane as plane
from .gloss import sketch as sketch
from .shapes import Icon as Base
from .shapes import Point, Points, rad
from .shapes import fade as fade
from .shapes import rp as rounded


def rp(p: Points, r: float) -> str:
    """Round polygon corners without running past adjacent midpoints."""
    return rounded(p, r * 0.55)


BASE = {
    "blue": "blue",
    "indigo": "teal",
    "mint": "gold",
    "coral": "red",
    "amber": "green",
    "violet": "purple",
    "slate": "slate",
}
FAMILIES: dict[str, str] = {}
for n_, t_ in C.items():
    for c_ in t_:
        if c_ != "#FFFFFF":
            FAMILIES.setdefault(c_, n_)
M: dict[str, tuple[str, ...]] = {}
NAME: dict[str, str] = {}


def theme(**over: str) -> None:
    """Map shared colour names to Classic shades for one drawing."""
    NAME.clear()
    NAME.update({k: k for k in C})
    NAME.update(BASE)
    NAME.update(over)
    for key, name in NAME.items():
        h, light, m, d, deep, _ = C[name]
        M[key] = (h, light, m, d, d, deep, deep)


def palette(c: str) -> tuple[str, ...]:
    """Look up the six Classic shades of a named colour."""
    return C[NAME.get(c, c)]


class Icon(Base):
    """Add outlines and edge lighting to a shared drawing."""

    def __init__(self) -> None:
        super().__init__()
        self.auto = True
        self.gradient_families: dict[str, str] = {}
        self.flat: tuple[str, int] | None = None

    def grad(self, stops: Sequence[str], p: Point, q: Point, o: float = 1) -> str:
        """Remember the colour family for automatic outlines."""
        u = super().grad(stops, p, q, o)
        f = [FAMILIES[c] for c in stops if c in FAMILIES]
        if f:
            self.gradient_families[u] = f[-1]
        return u

    def fam(self, c: str | None) -> str | None:
        """Identify the outline family of a fill or gradient."""
        return None if c is None else self.gradient_families.get(c) or FAMILIES.get(c)

    def group_scale(self) -> float:
        """Scale of the open groups, so outlines keep their width inside small marks."""
        st = [1.0]
        for b in self.elements:
            if b.startswith("<g"):
                m = re.search("scale\\(([-\\d.]+)", b)
                st.append(st[-1] * (abs(float(m[1])) if m else 1))
            elif b.startswith("</g") and len(st) > 1:
                st.pop()
        return max(0.4, st[-1])

    def path(
        self, d: str, fill: str = "none", line: str | None = None, w: float = 1.15, o: float = 1
    ) -> None:
        """Light the edges of a filled path or outline a stroke."""
        raw = super().path
        z = 1 / self.group_scale() if self.auto else 1
        if not self.auto:
            return raw(d, fill, line, w, o)
        if fill != "none":
            f = self.fam(fill)
            if not f or line:
                return raw(d, fill, line, w, o)
            raw(d, fill, C[f][5], round(z, 2), o)
            p = getattr(d, "pts", None)
            if p:
                bevel(self, p, o)
            return
        f = self.fam(line)
        if not f or w < 1.6:
            return raw(d, fill, line, w, o)
        ln = C[f][5]
        side = line == C[f][4]
        if side:
            self.flat = (d, len(self.elements))
            raw(d, "none", ln, round(w + 1.9 * z, 2), o)
            raw(d, "none", line, w, o)
            return
        if self.flat and self.flat[0] == d:
            self.elements.insert(
                max(0, self.flat[1] - 1),
                f'<path d="{d}" fill="none" stroke="{ln}" stroke-width="'
                f'{w + 1.9 * z:.2f}" stroke-linejoin="round" stroke-linecap="round"/>',
            )
        else:
            raw(d, "none", ln, round(w + (1.9 if w >= 3 else 1.5) * z, 2), o)
        self.flat = None
        raw(d, "none", line, w, o)
        if w >= 3:
            self.elements.append(
                f'<path d="{d}" transform="translate({-w * 0.13:.2f} {-w * 0.17:.2f})" '
                f'fill="none" stroke="#FFFFFF" stroke-width="{w * 0.24:.2f}" '
                'stroke-linejoin="round" stroke-linecap="round" opacity=".78"/>'
            )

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
        """Outline an ellipse and highlight small round marks."""
        f = self.auto and (not line) and self.fam(fill)
        if not f:
            return super().ell(x, y, rx, ry, fill, line, w, o)
        super().ell(x, y, rx, ry, fill, C[f][5], round(1 / self.group_scale(), 2), o)
        if fill != C[f][4] and 3 <= rx < 1.3 * ry:
            super().ell(
                round(x - rx * 0.28, 2),
                round(y - ry * 0.38, 2),
                round(rx * 0.42, 2),
                round(ry * 0.3, 2),
                "#FFFFFF",
                o=0.85,
            )


def raw[**P](
    fn: Callable[Concatenate[Icon, P], None],
) -> Callable[Concatenate[Icon, P], None]:
    """Suspend automatic outlines for shapes with explicit edge lighting."""

    def g(i: Icon, /, *a: P.args, **k: P.kwargs) -> None:
        was, i.auto = (i.auto, False)
        try:
            return fn(i, *a, **k)
        finally:
            i.auto = was

    return g


def area(p: Points) -> float:
    """Return the signed polygon area for edge lighting."""
    return sum(p[k - 1][0] * p[k][1] - p[k][0] * p[k - 1][1] for k in range(len(p))) / 2


@raw
def bevel(i: Icon, p: Points, o: float = 1, d: float = 1.05) -> None:
    """White line just inside the edges that face the light (upper left)."""
    if len(p) > 14 or abs(area(p)) < 26:
        return
    s = 1 if area(p) > 0 else -1
    n = len(p)
    nrm = []
    for k in range(n):
        a, b = (p[k], p[(k + 1) % n])
        length = math.dist(a, b) or 1
        nrm.append((-(b[1] - a[1]) / length * s, (b[0] - a[0]) / length * s, length))

    def corner(k: int) -> Point:
        a, b = (nrm[k - 1], nrm[k % n])
        c = 1 + a[0] * b[0] + a[1] * b[1]
        c = max(c, 0.35)
        q = p[k % n]
        return (q[0] + (a[0] + b[0]) / c * d, q[1] + (a[1] + b[1]) / c * d)

    for k in range(n):
        x, y, length = nrm[k]
        lit = x * 0.45 + y * 0.89
        if lit > 0.3 and length > 5:
            u, v = (corner(k), corner(k + 1))
            i.line([lerp(u, v, 0.05), lerp(u, v, 0.95)], "#FFFFFF", 0.95, 0.82 * o)


def glow(
    i: Icon, x: float, y: float, rx: float, ry: float, c: str | None = None, a: float = 0.42
) -> None:
    """Place a soft shadow under the drawing."""
    if ry > 12:
        x, y, rx, ry = (24.5, 43, 22, 5)
    k = 1 if rx > 12 else 0.55
    Base.ell(
        i,
        x + 0.5,
        y + 0.6,
        rx,
        ry * 0.9,
        rad(
            i,
            [
                (0, "#04102E", round(0.6 * k, 2)),
                (0.55, "#04102E", round(0.3 * k, 2)),
                (1, "#04102E", 0),
            ],
        ),
    )


def colour_name(c: str) -> str:
    """Resolve a shared colour name to a Classic palette key."""
    return NAME.get(c, c)


@raw
def solid(
    i: Icon, c: str, a: float, b: float, z0: float, z1: float, cx: float, cy: float, r: float = 2.6
) -> None:
    """Project a rectangular block between two heights."""
    gloss.box(i, colour_name(c), a, b, z0, z1, cx, cy)


@raw
def pocket(i: Icon, c: str, a: float, dep: float, cx: float, cy: float, r: float = 2.2) -> None:
    """Shade the walls and floor of a square recess."""
    gloss.pocket(i, colour_name(c), a, dep, cx, cy)


@raw
def tube(i: Icon, c: str, x: float, y: float, rx: float, ry: float, h: float) -> None:
    """Draw a cylinder with a lit top and curved sides."""
    gloss.cyl(i, colour_name(c), x, y, rx, ry, h)


@raw
def poly(
    i: Icon, p: Points, c: str, r: float = 1.6, d: Point | None = None, sh: Point = (1, 1.6)
) -> None:
    """Draw a closed polygon."""
    _h, light, m, d_, k, ln = palette(c)
    dx, dy = (sh[0] * 0.9, sh[1] * 0.95)
    Base.path(i, rp([(x + dx, y + dy) for x, y in p], r), k, ln, 1)
    Base.path(i, rp([(x + dx * 0.5, y + dy * 0.5) for x, y in p], r), k, k, 0.6)
    xs = [x for x, _ in p]
    ys = [y for _, y in p]
    Base.path(i, rp(p, r), i.grad([light, m, d_], (min(xs), min(ys)), (max(xs), max(ys))), ln, 0.95)
    bevel(i, p)


def arrow(i: Icon, x: float, y0: float, y1: float, c: str, w: float = 2.9, hd: float = 7.2) -> None:
    """Draw a vertical arrow between the given ordinates."""
    s = 1 if y1 > y0 else -1
    n = y1 - s * 7.4
    x -= 0.4
    poly(
        i,
        [(x - w, y0), (x - w, n), (x - hd, n), (x, y1), (x + hd, n), (x + w, n), (x + w, y0)],
        c,
        0.8,
        sh=(1.5, 1.2),
    )


@raw
def sheet(i: Icon, c: str, q: Points, r: float = 2, al: float = 1) -> None:
    """Give a quadrilateral a thin edge."""
    h, light, m, d, k, ln = palette(c)
    Base.path(i, rp([(x, y + 2.2) for x, y in q], r), i.grad([d, k], q[0], q[2]), ln, 1)
    Base.path(
        i,
        rp(q, r),
        i.grad([h, light, m, d] if colour_name(c) != "slate" else [h, h, light, m], q[1], q[3]),
        ln,
        1,
    )
    bevel(i, q)


def glass(i: Icon, p: Points, c: str = "glass", o: float = 0.6) -> None:
    """Draw a transparent face with a bevel."""
    _h, _light, m, _d, _k, ln = palette(c)
    y = [b for _, b in p]
    Base.path(i, rp(p, 1.5), vfade(i, m, o * 1.1, o * 0.7, (24, min(y)), (24, max(y))), ln, 1)
    bevel(i, p)


OVERRIDES: dict[str, dict[str, str]] = {}


def colours(names: str, pre: str = "feature.", **k: str) -> None:
    """Register palette overrides for related commands."""
    for n in names.split():
        OVERRIDES.setdefault(pre + n, {}).update(k)


def feat(n: str) -> dict[str, str]:
    """Use red for the cut variants of additive features."""
    return dict(amber="red") if n.endswith("_cut") else {}


colours(
    "circular_pattern sketch_pattern curve_array table_pattern fill_pattern "
    "point_pattern pattern_chain",
    mint="teal",
    amber="gold",
)
colours("coord_system transform_handles", mint="green", amber="gold", indigo="purple")
colours(
    "draft wrap oring_groove ref_axis ref_point composite_curve point_curve "
    "transition_spiral sketch3d mark deform_point sprue_tree cosmetic_thread "
    "knurl crush_ribs joint_helper hinge surface_push face_seats "
    "stone_setting twist_lock sensor inlay sketched_bend gusset insert_bends "
    "gauge_table intersect contour cable_tie face_relation parting_line split_line",
    amber="orange",
)
colours("axis dimension point segment sketch", pre="filter.", mint="orange", indigo="purple")
colours("shaded shaded_edges", pre="view.", indigo="teal")
OVERRIDES["feature.circular_pattern"]["blue"] = "teal"
colours("helix", mint="gold", indigo="gold")
colours("import_mesh import_step", mint="green")
colours("corner_ears", amber="gold")
colours("part", pre="tree.", indigo="blue", mint="gold")
colours("folder solid_bodies", pre="tree.", indigo="orange", amber="gold")
colours("edit save_as edit_by_rule", pre="context.", indigo="dark", amber="gold", violet="pink")
OVERRIDES["file.save_as"] = OVERRIDES["edit.edit_by_rule"] = OVERRIDES["context.edit"]
colours("open", pre="file.", indigo="orange", blue="gold")
colours("save_increment", pre="file.", violet="orange")
colours("delete", pre="edit.", violet="steel", indigo="red")
colours("zebra", pre="evaluate.", indigo="dark")
colours("measure", pre="evaluate.", blue="gold", slate="dark")
colours(
    "mass_properties print_estimate", pre="evaluate.", blue="steel", indigo="blue", mint="orange"
)
colours("interference", pre="evaluate.", amber="red")
colours("delete", pre="graph.", violet="red")
colours("clear_orientation", pre="print.", violet="red")
colours("clear_fit", pre="print.", indigo="blue", slate="red")
colours("only_bodies only_edges", pre="select.", violet="red")
colours("only_faces", pre="select.", violet="red", mint="orange")
colours("to_faces", pre="select.", mint="orange")
colours("part_notes", pre="tools.", amber="gold")
colours("close_tab", pre="ui.", blue="steel")


def strip(
    i: Base, points: Points, colors: Sequence[str], dx: float = 13, dy: float = -8, t: float = 3.2
) -> None:
    """Draw the panels before the exposed cut edge."""
    seg = list(zip(points, points[1:], colors, strict=False))
    n = len(points)
    off = []
    for k in range(n):
        ns = []
        for a, b, _ in seg[max(0, k - 1) : k + 1]:
            length = math.dist(a, b)
            ns.append(((b[1] - a[1]) / length, -(b[0] - a[0]) / length))
        x = sum(v[0] for v in ns)
        y = sum(v[1] for v in ns)
        m = x * x + y * y or 1
        q = t * len(ns) / m
        q = min(q, t * 1.3)
        off.append((points[k][0] - x * q, points[k][1] - y * q))

    def panel(vertices: Points) -> None:
        for a, b, c in zip(vertices, vertices[1:], colors, strict=False):
            h, light, m_, d, _kk, _ln = palette(c)
            up = abs(b[0] - a[0]) > abs(b[1] - a[1])
            i.path(
                rp([a, (a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy), b], 0.4),
                i.grad([h, light, m_] if up else [light, m_, d], (a[0] + dx / 2, a[1] + dy), b),
            )

    panel(points if sum(p[1] for p in off) >= sum(p[1] for p in points) else off)
    for k, (a, b, c) in enumerate(seg):
        _h, _light, _m, d, kk, _ln = palette(c)
        i.path(rp([a, b, off[k + 1], off[k]], 0.3), i.grad([d, kk], a, b))


def prepare(name: str) -> None:
    """Choose the Classic palette for this icon."""
    group = name.split(".")[0]
    colours = (
        feat(name)
        if group == "feature"
        else dict(
            mint="green",
            amber="orange",
            indigo="purple" if group in ("sketch", "tree", "view", "relation") else "teal",
        )
    )
    theme(**{**colours, **OVERRIDES.get(name, {})})
