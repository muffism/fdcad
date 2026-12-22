"""Matte surfaces and soft shadows."""

from __future__ import annotations

import math

from .shapes import Icon as Icon
from .shapes import Point, Points, pr, rp, shr
from .shapes import fade as fade

M = {
    "blue": ("#C3DCFF", "#8DBBFF", "#6BA3FF", "#3F7DF6", "#3A72EE", "#2450C9", "#2A56D0"),
    "indigo": ("#D3CEFF", "#A9A0FF", "#8C80FF", "#6554F0", "#5C4AE6", "#4030BC", "#4433C4"),
    "mint": ("#B9FBE0", "#6CEBBB", "#3FDCA3", "#14B981", "#12AE7A", "#07855D", "#0A8F64"),
    "coral": ("#FFD0CC", "#FF9C96", "#FF7F7A", "#F5494F", "#EA3E48", "#BE1F38", "#C9243C"),
    "amber": ("#FFEBB0", "#FFD166", "#FFC043", "#FB9B0F", "#F5900A", "#CF6A00", "#D97400"),
    "violet": ("#EBD2FF", "#CF9DFF", "#B97BFF", "#9145F5", "#8639EC", "#6420BE", "#6D28C9"),
    "slate": ("#FFFFFF", "#E6EDFA", "#D5E0F5", "#B2C2E2", "#A6B8DC", "#7F94C0", "#6D83B3"),
}
M["yellow"] = ("#FFF8BE", "#FFF298", "#FFE34A", "#FFCC15", "#F8AA00", "#D78B04", "#EEB812")


def glow(
    i: Icon, x: float, y: float, rx: float, ry: float, c: str | None = "#1B2F7A", a: float = 0.42
) -> None:
    """Place a soft shadow under the drawing."""
    n = f"g{len(i.definitions)}"
    i.definitions.append(
        f'<radialGradient id="{n}" cx="50%" cy="50%" r="50%"><stop offset="0" '
        f'stop-color="{c}" stop-opacity="{a}"/><stop offset=".6" stop-color="{c}" '
        f'stop-opacity="{a * 0.4:.2f}"/><stop offset="1" stop-color="{c}" '
        'stop-opacity="0"/></radialGradient>'
    )
    i.ell(x, y, rx, ry, f"url(#{n})")


def solid(
    i: Icon, c: str, a: float, b: float, z0: float, z1: float, cx: float, cy: float, r: float = 2.6
) -> None:
    """Project a rectangular block between two heights."""
    t1, t2, l1, l2, r1, r2, _g = M[c]
    project = pr(cx, cy)
    left, bottom, right, top = (
        project(-a, -b, z1),
        project(a, -b, z1),
        project(a, b, z1),
        project(-a, b, z1),
    )
    l0, f0, r0 = (project(-a, b, z0), project(a, b, z0), project(a, -b, z0))
    i.path(rp([left, bottom, r0, f0, l0, top], r), i.grad([t1, t2, l1], left, f0))
    q = r * 0.55
    k = 0.985
    i.path(rp(shr([top, right, f0, l0], k), q), i.grad([l1, l2], top, f0))
    i.path(rp(shr([right, bottom, r0, f0], k), q), i.grad([r1, r2], right, r0))
    i.path(rp(shr([left, bottom, right, top], 0.975), r * 0.8), i.grad([t1, t2], left, right))


def pocket(i: Icon, c: str, a: float, dep: float, cx: float, cy: float, r: float = 2.2) -> None:
    """Shade the walls and floor of a square recess."""
    t1, t2, l1, l2, r1, r2, _g = M[c]
    span = 1.732 * a
    xs = 1.732 * (2 * a - dep) / 2

    def o(x: float, y: float) -> Point:
        return (cx + x, cy + y)

    i.path(
        rp([o(0, -a), o(span, 0), o(0, a), o(-span, 0)], r), i.grad([r2, r1], o(-span, 0), o(0, a))
    )
    i.path(
        rp([o(0, -a + 0.3), o(span - 1, 0), o(xs, dep / 2), o(0, dep - a)], 0.8),
        i.grad([l1, l2], o(span, 0), o(0, dep - a)),
    )
    i.path(
        rp([o(0, dep - a), o(xs, dep / 2), o(0, a - 0.3), o(-xs, dep / 2)], 1.4),
        i.grad([t2, t1], o(0, dep - a), o(0, a)),
    )


def poly(
    i: Icon, p: Points, c: str, r: float = 1.6, d: Point | None = None, sh: Point = (1, 1.6)
) -> None:
    """Draw a closed polygon."""
    _t1, t2, l1, l2, _r1, r2, _g = M[c]
    i.path(rp([(x + sh[0], y + sh[1]) for x, y in p], r), r2, o=0.95)
    xs = [x for x, _ in p]
    ys = [y for _, y in p]
    i.path(rp(p, r), i.grad([t2, l1, l2], (min(xs), min(ys)), (max(xs), max(ys))))


def arrow(i: Icon, x: float, y0: float, y1: float, c: str, w: float = 3.1, hd: float = 7.6) -> None:
    """Draw a vertical arrow between the given ordinates."""
    s = 1 if y1 > y0 else -1
    n = y1 - s * 7.6
    poly(
        i,
        [(x - w, y0), (x - w, n), (x - hd, n), (x, y1), (x + hd, n), (x + w, n), (x + w, y0)],
        c,
        1.9,
        sh=(0.9, 1.2),
    )


def tube(i: Icon, c: str, x: float, y: float, rx: float, ry: float, h: float) -> None:
    """Draw a cylinder with a lit top and curved sides."""
    t1, t2, l1, l2, r1, r2, _g = M[c]
    i.path(
        f"M{x - rx} {y} V{y + h} A{rx} {ry} 0 0 0 {x + rx} {y + h} V{y} Z",
        i.grad([l2, l1, l1, l2, r1, r2], (x - rx, 0), (x + rx, 0)),
    )
    i.ell(x, y, rx, ry, i.grad([t1, t2], (x - rx, y - ry), (x + rx, y + ry)))


def extrude() -> Icon:
    """Draw a raised square boss."""
    i = Icon()
    glow(i, 24, 41, 23, 6.5)
    solid(i, "blue", 13.6, 13.6, -7, 0, 24, 28.5)
    project = pr(24, 28.5)
    i.path(
        rp([project(-9.5, -9.5), project(12.8, -9.5), project(12.8, 11), project(-9.5, 11)], 3),
        "#1B3FB0",
        o=0.28,
    )
    solid(i, "mint", 9, 9, 0, 11.5, 24, 28.5)
    arrow(i, 24, 17, 0.8, "amber", 2.9, 7)
    return i


def cut() -> Icon:
    """Draw a square cut and direction arrow."""
    i = Icon()
    glow(i, 24, 41, 23, 6.5)
    solid(i, "blue", 13.8, 13.8, -15, 0, 24, 18, 3)
    pocket(i, "coral", 9, 8, 24, 18)
    arrow(i, 24, 0.8, 21, "amber", 2.8, 6.8)
    return i


def edge(rnd: bool) -> Icon:
    """Draw the rounded or chamfered edge."""
    i = Icon()
    glow(i, 24, 41, 23, 6.5)
    project = pr(24, 24.5)
    span = height = 13.8
    upper, bottom = (7, -9)
    r = 16 if rnd else 12
    t1, t2, l1, l2, r1, r2, _ = M["blue" if rnd else "indigo"]
    o = M["amber" if rnd else "coral"]
    near = 20
    arc = (
        [
            (
                height - r + r * math.sin(a * math.pi / 2 / near),
                upper - r + r * math.cos(a * math.pi / 2 / near),
            )
            for a in range(near + 1)
        ]
        if rnd
        else [(height - r, upper), (height, upper - r)]
    )
    sil = [
        project(-span, -height, upper),
        project(span, -height, upper),
        project(span, -height, bottom),
        project(span, height, bottom),
        project(-span, height, bottom),
    ] + [project(-span, *a) for a in arc[::-1]]
    i.path(rp(sil, 2.6), i.grad([t1, l1], sil[0], sil[3]))
    front = [
        project(-span, height, upper - r),
        project(span, height, upper - r),
        project(span, height, bottom),
        project(-span, height, bottom),
    ]
    if upper - r > bottom + 0.6:
        i.path(rp(shr(front, 0.985), 1.2), i.grad([l1, l2], front[0], front[2]))
    side = (
        [project(span, -height, upper)]
        + [project(span, *a) for a in arc]
        + [project(span, height, bottom), project(span, -height, bottom)]
    )
    i.path(rp(side, 1.5), i.grad([r1, r2], side[1], side[-1]))
    highlight = [
        project(-span, -height, upper),
        project(span, -height, upper),
        project(span, height - r, upper),
        project(-span, height - r, upper),
    ]
    i.path(rp(shr(highlight, 0.98), 1.8), i.grad([t1, t2], highlight[0], highlight[2]))
    st = [project(-span, *a) for a in arc] + [project(span, *a) for a in arc[::-1]]
    m = project(0, *arc[0])
    e = project(0, *arc[-1])
    nx, ny = (-0.5, 0.866)
    t = (e[0] - m[0]) * nx + (e[1] - m[1]) * ny
    i.path(
        rp(st, 1.1),
        i.grad(
            [o[1], o[0], o[1], o[2], o[3], o[4]] if rnd else [o[1], o[2], o[3]],
            m,
            (m[0] + nx * t, m[1] + ny * t),
        ),
    )
    return i


def sweep() -> Icon:
    """Draw a swept profile."""
    i = Icon()
    glow(i, 24, 42, 20, 5)
    m = M["mint"]
    d = "M10 36.5 C10 14 33 34 36.5 12.5"
    for c, w, dx in (
        (m[5], 15, 0.6),
        (m[4], 14, 0),
        (m[3], 12.4, -0.6),
        (m[2], 9, -1.4),
        (m[1], 5, -2.1),
    ):
        i.elements.append(
            f'<path d="{d}" transform="translate({dx} {dx * 0.8:.2f})" fill="none" '
            f'stroke="{c}" stroke-width="{w}" stroke-linecap="round"'
            + (' opacity="0.55"' if w < 10 else "")
            + "/>"
        )
    a = M["amber"]
    i.ell(36.5, 11.4, 8.4, 5.6, a[4])
    i.ell(36.5, 10, 8.4, 5.6, i.grad([a[0], a[1], a[2]], (28, 5), (45, 15)))
    return i


def pattern() -> Icon:
    """Draw a linear pattern."""
    i = Icon()
    for x, y, c in ((9.6, 13, "amber"), (24, 20, "blue"), (38.4, 27, "blue")):
        glow(i, x, y + 9.6, 10.5, 3.2)
        solid(i, c, 5.5, 5.5, -6.8, 4.8, x, y, 1.8)
    poly(
        i,
        [(2.6, 30.5), (23.6, 40), (25.2, 36.2), (34.6, 44.6), (22, 46.6), (23.2, 43.4), (2, 34.4)],
        "coral",
        1.5,
        sh=(0.4, 1),
    )
    return i


def mirror() -> Icon:
    """Reflect a profile across a reference plane."""
    i = Icon()
    glow(i, 24, 42, 23, 5.5)
    for s, c in ((-1, "blue"), (1, "mint")):

        def f(x: float, y: float, s: float = s) -> Point:
            return (24 + s * x, y)

        q = M[c]
        i.path(
            rp([f(6.8, 9.6), f(9.6, 10), f(22.6, 29), f(22.6, 40.5), f(9, 40.5), f(6.8, 40)], 2.4),
            i.grad([q[0], q[1]], f(7, 10), f(22, 30)),
        )
        i.path(
            rp([f(6.8, 13), f(20.4, 32), f(20.4, 40.5), f(6.8, 40.5)], 2),
            i.grad([q[2], q[3]] if s < 0 else [q[2], q[4]], f(7, 13), f(20, 40)),
        )
    v = M["violet"]
    i.path(
        rp([(20.6, 9), (27.4, 2.6), (27.4, 39), (20.6, 45.6)], 1.8),
        fade(i, [(0, v[0], 0.95), (1, v[3], 0.88)], (20, 4), (28, 45)),
    )
    return i


def sheet(i: Icon, c: str, q: Points, r: float, al: float = 1) -> None:
    """Give a quadrilateral a thin edge."""
    m = M[c]
    i.path(rp([(x, y + 2.4) for x, y in q], r), m[4])
    i.path(rp(q, r), i.grad([m[0], m[1], m[2]], q[1], q[3]))


def sketch() -> Icon:
    """Draw the sketch sheet and pencil."""
    i = Icon()
    glow(i, 24, 39, 24, 7)
    sheet(i, "slate", [(1, 37.5), (11, 13), (47, 13), (37, 37.5)], 3.4)
    b = M["blue"]
    i.path("M8.5 32.5 C13 13 19 37 26 27.5", "none", b[3], 3.2)
    a = M["amber"]
    i.path(rp([(27, 31), (33, 30), (44, 14), (40, 13)], 1.5), "#33457A", o=0.2)
    i.path(rp([(25.8, 23.4), (39.6, 2.4), (43.2, 4.8), (29.4, 25.8)], 1.6), a[1])
    i.path(
        rp([(28.6, 25.2), (42.4, 4.2), (46.8, 7.2), (33, 28.2)], 1.6),
        i.grad([a[3], a[4]], (30, 20), (36, 24)),
    )
    i.path(rp([(25.8, 23.4), (33, 28.2), (24.4, 32)], 0.9), "#FFE4C4")
    i.path(rp([(25, 28.2), (28, 30.4), (24.4, 32)], 0.5), "#27335C")
    c = M["coral"]
    i.path(
        rp([(37.7, 5.2), (40.3, 1.2), (47.6, 6), (45, 10)], 1.5),
        i.grad([c[1], c[3]], (38, 3), (47, 8)),
    )
    return i


def plane() -> Icon:
    """Draw a reference plane."""
    i = Icon()
    glow(i, 24, 40, 24, 6, "#4B1D95", 0.36)
    v = M["violet"]
    q = [(1.6, 36.5), (13.4, 9), (46.4, 9), (34.6, 36.5)]
    i.path(rp([(x, y + 2.2) for x, y in q], 3.4), v[4], o=0.8)
    i.path(rp(q, 3.4), fade(i, [(0, v[0], 0.96), (0.5, v[1], 0.92), (1, v[3], 0.92)], q[1], q[3]))
    i.path(rp([(7.6, 32.6), (16.4, 12.6), (24.4, 12.6), (15.6, 32.6)], 2), "#FFFFFF", o=0.3)
    a = M["amber"]
    i.ell(24.3, 24.2, 4, 4, v[5], o=0.35)
    i.ell(24, 22.8, 4, 4, i.grad([a[0], a[2], a[3]], (21, 19), (27, 27)))
    return i
