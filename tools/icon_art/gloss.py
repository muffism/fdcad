"""Classic solids with highlights along the lit edges."""

from __future__ import annotations

import math

from .shapes import Icon, Point, Points, pr, rad

C = {
    "blue": ("#F2FAFF", "#B4DCFF", "#56A8FF", "#1F6CDB", "#1149A6", "#0B2F6E"),
    "gold": ("#FFFCE3", "#FFE98A", "#FFC42B", "#EE9200", "#BF6A00", "#6B3A00"),
    "green": ("#EAFFE8", "#9AF0A2", "#35CC5C", "#109242", "#0A6B2F", "#064420"),
    "red": ("#FFEFEA", "#FFB09E", "#FA5A42", "#CC2512", "#8F140A", "#5A0B05"),
    "teal": ("#EBFFFC", "#9DF2EA", "#2ACBC2", "#0C9698", "#066A70", "#034045"),
    "purple": ("#FAF2FF", "#DDBDFF", "#A86BFA", "#7434D0", "#4F1C9C", "#33106B"),
    "orange": ("#FFF6E6", "#FFD199", "#FF982E", "#E26500", "#A84500", "#632800"),
}
C.update(
    {
        "blue": ("#FFFFFF", "#C4E6FF", "#5DB0FF", "#1A6BE8", "#0B3FA8", "#072A6B"),
        "pink": ("#FFF2FA", "#FFC0E2", "#FF64B4", "#DB2183", "#990F5B", "#570633"),
    }
)
C["steel"] = ("#FFFFFF", "#EAF1FA", "#C3D0E2", "#8698B4", "#5B6C8A", "#26344E")
C["slate"] = ("#FFFFFF", "#F2F8FF", "#DCEAFA", "#A9BEDC", "#6F88AE", "#1F3357")
C["dark"] = ("#C9D4E8", "#93A4C4", "#5F7299", "#3A4A6E", "#26334F", "#0F1830")
C["glass"] = ("#FFFFFF", "#DDF6FF", "#A5E2FC", "#5CB4E4", "#2D7DB4", "#0D3A66")
C["yellow"] = ("#FFFFF0", "#FFF59B", "#FFDF1F", "#F5B800", "#C98A00", "#5E3C00")


def fade(i: Icon, c: str, a0: float, a1: float, p: Point, q: Point) -> str:
    """Define a gradient with varying opacity."""
    n = f"g{len(i.definitions)}"
    i.definitions.append(
        f'<linearGradient id="{n}" gradientUnits="userSpaceOnUse" x1="{p[0]:.2f}" '
        f'y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}"><stop offset="0" '
        f'stop-color="{c}" stop-opacity="{a0}"/><stop offset="1" stop-color="{c}" '
        f'stop-opacity="{a1}"/></linearGradient>'
    )
    return f"url(#{n})"


def lerp(a: Point, b: Point, t: float) -> Point:
    """Interpolate between two points."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def box(
    i: Icon,
    c: str,
    a: float,
    b: float,
    z0: float,
    z1: float,
    cx: float,
    cy: float,
    glint: bool = True,
) -> None:
    """Draw a block with edge highlights."""
    h, light, m, d, k, ln = C[c]
    project = pr(cx, cy)
    t = min(1.5, a * 0.16)
    left, back, right, top = (
        project(-a, -b, z1),
        project(a, -b, z1),
        project(a, b, z1),
        project(-a, b, z1),
    )
    l0, f0, r0 = (project(-a, b, z0), project(a, b, z0), project(a, -b, z0))
    i.poly([top, right, f0, l0], i.grad([light, m, d, m], lerp(top, right, 0.2), lerp(l0, f0, 0.7)))
    i.poly([right, back, r0, f0], i.grad([d, k, k, d], lerp(right, back, 0.4), lerp(f0, r0, 0.6)))
    i.poly([left, back, right, top], i.grad([h, light, m], left, right))
    i.poly(
        [left, lerp(left, back, 0.62), lerp(top, right, 0.3), top],
        fade(i, "#FFFFFF", 0.75, 0.08, left, lerp(top, right, 0.5)),
    )

    def highlight(p: Point, q: Point, g: str, w: float, o: float) -> None:
        return i.line([lerp(p, q, 0.03), lerp(p, q, 0.97)], g, w, o)

    highlight((top[0], top[1] + 0.5), (right[0], right[1] + 0.5), light, t * 1.5, 0.95)
    highlight((right[0], right[1] + 0.5), (back[0], back[1] + 0.5), m, t * 1.5, 0.95)
    highlight((right[0], right[1] + 1), f0, light, t * 1.1, 0.75)
    highlight((top[0], top[1] + 0.35), (right[0], right[1] + 0.35), "#FFFFFF", t * 0.6, 1)
    highlight(right, lerp(right, f0, 0.7), "#FFFFFF", t * 0.4, 0.8)
    highlight((right[0], right[1] + 0.35), lerp(right, back, 0.75), "#FFFFFF", t * 0.4, 0.75)
    i.ell(right[0], right[1] + 0.5, t * 0.75, t * 0.65, "#FFFFFF")
    i.poly([left, back, r0, f0, l0, top], "none", ln, 1.05)


def pocket(i: Icon, c: str, a: float, dep: float, cx: float, cy: float) -> None:
    """Shade the walls and floor of a square recess."""
    _h, light, m, d, k, ln = C[c]
    span = 1.732 * a
    xs = 1.732 * (2 * a - dep) / 2

    def o(x: float, y: float) -> Point:
        return (cx + x, cy + y)

    i.poly(
        [o(0, -a), o(-span, 0), o(-xs, dep / 2), o(0, dep - a)],
        i.grad([k, ln], o(0, -a), o(-xs, dep / 2)),
    )
    i.poly(
        [o(0, -a), o(span, 0), o(xs, dep / 2), o(0, dep - a)],
        i.grad([light, m, d], o(span, 0), o(0, dep - a)),
    )
    front = [o(0, dep - a), o(xs, dep / 2), o(0, a), o(-xs, dep / 2)]
    i.poly(front, i.grad([d, m, light], front[3], front[1]))
    i.poly(
        [
            front[3],
            front[0],
            o(xs * 0.35, dep - a + xs * 0.2),
            o(-xs * 0.55, dep / 2 + (a - dep / 2) * 0.45),
        ],
        "#3A0500",
        o=0.28,
    )
    i.poly([o(0, -a), o(span, 0), o(0, a), o(-span, 0)], "none", ln, 1)
    i.line([o(-span - 0.3, 0.8), o(0, a + 1), o(span + 0.3, 0.8)], "#FFFFFF", 1.1, 0.95)


def solid_arrow(
    i: Icon, p: Points, c: str, dx: float = 1.7, dy: float = 1.1, gl: Points | None = None
) -> None:
    """Add depth and a highlight to an arrow."""
    _h, light, m, d, k, ln = C[c]
    for t in (1, 0.66, 0.33):
        i.poly(
            [(x + dx * t, y + dy * t) for x, y in p], k, ln if t == 1 else k, 1 if t == 1 else 0.6
        )
    xs = [x for x, _ in p]
    ys = [y for _, y in p]
    i.poly(p, i.grad([light, m, d], (min(xs), min(ys)), (max(xs), max(ys))), ln, 0.9)
    if gl:
        i.line(gl, "#FFFFFF", 1.2, 0.9)


def arrow(i: Icon, x: float, y0: float, y1: float, c: str, w: float = 2.9, hd: float = 7.2) -> None:
    """Draw a vertical arrow between the given ordinates."""
    s = 1 if y1 > y0 else -1
    n = y1 - s * 7.4
    x -= 0.8
    solid_arrow(
        i,
        [(x - w, y0), (x + w, y0), (x + w, n), (x + hd, n), (x, y1), (x - hd, n), (x - w, n)],
        c,
        gl=[
            (x - w + 1.3, y0 - s * -1.2),
            (x - w + 1.3, n + s * 0.6),
            (x - hd + 3, n + s * 0.9),
            (x - 0.4, y1 - s * 2.2),
        ],
    )


def cyl(i: Icon, c: str, x: float, y: float, rx: float, ry: float, hgt: float) -> None:
    """Shade a vertical cylinder."""
    h, light, m, d, k, ln = C[c]
    i.path(
        f"M{x - rx} {y} V{y + hgt} A{rx} {ry} 0 0 0 {x + rx} {y + hgt} V{y} Z",
        i.grad([d, m, light, h, light, m, d, k, k, d], (x - rx, 0), (x + rx, 0)),
        ln,
        1.05,
    )
    i.ell(x, y, rx, ry, i.grad([h, light, m, light], (x - rx, y - ry), (x + rx, y + ry)), ln, 0.9)
    i.path(
        f"M{x - rx + 0.9} {y + 1.1} A{rx} {ry} 0 0 0 {x + rx - 0.9} {y + 1.1}",
        "none",
        "#FFFFFF",
        1.1,
        0.9,
    )
    i.ell(
        x - rx * 0.35,
        y - ry * 0.3,
        rx * 0.45,
        ry * 0.38,
        rad(i, [(0, "#FFFFFF", 0.9), (1, "#FFFFFF", 0)]),
    )


def extrude() -> Icon:
    """Draw a raised square boss."""
    i = Icon()
    i.shadow()
    box(i, "blue", 13.5, 13.5, -7, 0, 24, 28)
    project = pr(24, 28)
    i.poly(
        [
            project(-8, -9, 0),
            project(12.6, -9, 0),
            project(12.6, 9.5, 0),
            project(9, 12, 0),
            project(-8, 9.5, 0),
        ],
        "#04205E",
        o=0.32,
    )
    box(i, "gold", 8.8, 8.8, 0, 11, 24, 28)
    arrow(i, 24, 17.5, 1, "green")
    return i


def cut() -> Icon:
    """Draw a square cut and direction arrow."""
    i = Icon()
    i.shadow()
    box(i, "blue", 13.7, 13.7, -15, 0, 24, 17.5)
    pocket(i, "red", 8.8, 8, 24, 17.3)
    arrow(i, 24.4, 0.8, 20.5, "red", 2.6, 6.4)
    return i


def hole() -> Icon:
    """Draw the hole tool."""
    i = Icon()
    i.shadow()
    box(i, "blue", 13.7, 13.7, -13.5, 0, 24, 18.5)
    r = C["red"]
    x, y = (24, 18.3)
    i.ell(
        x,
        y,
        13,
        7.4,
        i.grad([r[5], r[4], r[3], r[2], r[1], r[0], r[1]], (x - 13, 0), (x + 13, 0)),
        r[5],
        1,
    )
    i.path(
        f"M{x - 11.6} {y + 3.3} A13 7.4 0 0 1 {x + 11.6} {y + 3.3} A13 7.4 0 0 1 "
        f"{x - 11.6} {y + 3.3} Z",
        i.grad(["#2B0300", r[4]], (x - 11, 0), (x + 11, 0)),
    )
    i.path(f"M{x - 13} {y + 2} A13.9 8.2 0 0 0 {x + 13} {y + 2}", "none", "#FFFFFF", 1.2, 0.95)
    return i


def edge(rnd: bool) -> Icon:
    """Draw the rounded or chamfered edge."""
    i = Icon()
    i.shadow()
    project = pr(24, 24)
    h, light, m, d, k, ln = C["blue" if rnd else "teal"]
    o = C["orange" if rnd else "pink"]
    span = height = 13.7
    upper, bottom = (6.5, -9.5)
    r = 14.5 if rnd else 10.5
    near = 16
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
    left, back, right, top = (
        project(-span, -height, upper),
        project(span, -height, upper),
        project(span, height - r, upper),
        project(-span, height - r, upper),
    )
    i.poly([left, back, right, top], i.grad([h, light, m], left, right))
    i.poly([left, lerp(left, back, 0.6), lerp(top, right, 0.35), top], "#FFFFFF", o=0.4)
    front = [
        project(-span, height, upper - r),
        project(span, height, upper - r),
        project(span, height, bottom),
        project(-span, height, bottom),
    ]
    i.poly(front, i.grad([m, d, m], front[0], front[2]))
    side = (
        [back]
        + [project(span, *a) for a in arc]
        + [project(span, height, bottom), project(span, -height, bottom)]
    )
    i.poly(side, i.grad([d, k, k, d], right, side[-2]))
    st = [project(-span, *a) for a in arc] + [project(span, *a) for a in arc[::-1]]
    mid = project(0, *arc[0])
    nx, ny = (-0.5, 0.866)
    e = project(0, *arc[-1])
    t = (e[0] - mid[0]) * nx + (e[1] - mid[1]) * ny
    i.poly(
        st,
        i.grad(
            [o[2], o[1], "#FFFFFF", o[1], o[2], o[2], o[3], o[4], o[3]]
            if rnd
            else [o[1], o[2], o[3]],
            mid,
            (mid[0] + nx * t, mid[1] + ny * t),
        ),
        o[5],
        0.95,
    )
    if not rnd:
        i.poly(
            [st[0], lerp(st[0], st[1], 0.45), lerp(st[3], st[2], 0.25), lerp(st[0], st[3], 0.999)],
            "#FFFFFF",
            o=0.35,
        )
        i.line([lerp(st[0], st[1], 0.03), lerp(st[0], st[1], 0.97)], "#FFFFFF", 1.1, 0.95)
        i.line([lerp(st[3], st[2], 0.03), lerp(st[3], st[2], 0.97)], o[0], 1, 0.8)
    i.line([(q[0] + 0.7, q[1] + 0.3) for q in st[len(arc) :][::-1]], o[0], 1, 0.85)
    i.line([lerp(right, back, 0.05), lerp(right, back, 0.95)], "#FFFFFF", 1, 0.9)
    i.poly(
        [
            left,
            back,
            project(span, -height, bottom),
            project(span, height, bottom),
            project(-span, height, bottom),
        ]
        + [project(-span, *a) for a in arc[::-1]],
        "none",
        ln,
        1.05,
    )
    return i


def shell() -> Icon:
    """Draw a hollow block."""
    i = Icon()
    i.shadow()
    box(i, "teal", 13.7, 13.7, -15, 0, 24, 17.5)
    pocket(i, "orange", 10.8, 12, 24, 17.3)
    return i


def revolve() -> Icon:
    """Draw a revolved boss."""
    i = Icon()
    i.shadow()
    cyl(i, "gold", 24, 32, 19.5, 7, 5.5)
    i.ell(25.5, 32.5, 14, 4.6, "#7A3E00", o=0.35)
    cyl(i, "gold", 24, 20.5, 11.5, 4.3, 11)
    g = C["gold"]
    i.ell(24, 20.5, 5.6, 2.1, i.grad([g[5], g[4], g[2]], (18, 0), (30, 0)), g[5], 0.8)
    q = C["green"]
    for c, w, dy in (
        (q[5], 7, 1.2),
        (q[4], 5.4, 1.2),
        (q[5], 5.6, 0),
        (q[2], 4, 0),
        (q[1], 2.2, -0.5),
        ("#FFFFFF", 0.8, -0.9),
    ):
        i.path(f"M5.5 {18 + dy} A19 10 0 0 1 34 {8 + dy}", "none", c, w)
    solid_arrow(
        i, [(32.5, 0.8), (45.5, 12.2), (30.8, 15)], "green", 1.2, 1.4, [(33.8, 3.4), (42.8, 11.3)]
    )
    return i


def pattern() -> Icon:
    """Draw a linear pattern."""
    i = Icon()
    for x, y, c in ((9.6, 12.5, "gold"), (24, 19.5, "teal"), (38.4, 26.5, "teal")):
        i.shadow(x + 0.6, y + 9.6, 10, 2.8)
        box(i, c, 5.4, 5.4, -6.8, 4.6, x, y)
    solid_arrow(
        i,
        [
            (2.5, 29.5),
            (24, 39.6),
            (25.8, 35.6),
            (35, 45),
            (21.8, 48 - 0.6),
            (23, 43.8),
            (1.6, 33.6),
        ],
        "orange",
        0.9,
        -1.2 + 2,
        [(3.4, 31), (24.6, 41)],
    )
    return i


def sweep() -> Icon:
    """Draw a swept profile."""
    i = Icon()
    i.shadow(24, 43, 18, 3.8)
    g = C["gold"]
    d = "M9.5 37 C9.5 15 34 34 36.5 12"
    for c, w, dx, o in (
        (g[5], 16, 0, 1),
        (g[4], 14, 0, 1),
        (g[3], 12, -0.7, 1),
        (g[2], 9.4, -1.3, 1),
        (g[1], 6, -2, 1),
        ("#FFFFFF", 2.2, -2.6, 0.95),
        (g[1], 1.4, 4.9, 0.75),
    ):
        i.elements.append(
            f'<path d="{d}" transform="translate({dx} {dx * 0.8:.2f})" fill="none" '
            f'stroke="{c}" stroke-width="{w}" stroke-linecap="round" opacity="{o}"/>'
        )
    q = C["green"]
    i.ell(36.5, 11, 8.3, 5.4, q[4], q[5], 1)
    i.ell(36.5, 10, 8.3, 5.4, i.grad([q[0], q[1], q[2], q[3]], (28, 5), (45, 16)), q[5], 0.95)
    i.ell(34, 8.4, 4, 1.9, "#FFFFFF", o=0.7)
    return i


def mirror() -> Icon:
    """Reflect a profile across a reference plane."""
    i = Icon()
    i.shadow(24, 42, 23, 4.4)
    p = C["purple"]

    def half(c: str, s: float) -> None:
        q = C[c]

        def f(x: float, y: float) -> Point:
            return (24 + s * x, y)

        i.poly(
            [f(20.5, 40), f(20.5, 30), f(7.5, 12), f(7.5, 40)],
            i.grad([q[1], q[2], q[3]], f(21 if s < 0 else 7, 12), f(7 if s < 0 else 21, 40)),
            q[5],
            1.05,
        )
        i.poly(
            [f(7.5, 12), f(20.5, 30), f(22.6, 28.6), f(9.6, 10.4)],
            i.grad([q[0], q[1]], f(8, 10), f(21, 30)),
            q[5],
            0.95,
        )
        i.line([f(19, 38.6), f(8.9, 38.6)], q[1], 1, 0.8)
        i.line([f(8.9, 16.6), f(19.3, 31)], "#FFFFFF", 1.2, 0.9)

    half("teal", -1)
    half("orange", 1)
    i.poly(
        [(21.2, 9), (26.8, 3), (26.8, 39), (21.2, 46)],
        i.grad([p[0], p[1], p[2], p[3]], (20, 4), (28, 46)),
        p[5],
        1,
    )
    i.line([(22.4, 10), (22.4, 43)], "#FFFFFF", 1.1, 0.95)
    return i


def sketch() -> Icon:
    """Draw the sketch sheet and pencil."""
    i = Icon()
    b = C["blue"]
    i.poly(
        [(3, 43), (13, 20), (48, 20), (38, 43)], fade(i, "#04102E", 0.5, 0.1, (10, 43), (30, 20))
    )
    q = [(1.5, 38), (11.5, 14), (46, 14), (36, 38)]
    i.poly([(x, y + 2) for x, y in q], b[3], b[5], 1)
    i.poly(q, i.grad(["#FFFFFF", b[1], b[2]], q[1], q[3]), b[5], 1)
    for a in (0.2, 0.4, 0.6, 0.8):
        i.line([(1.5 + 10 * a, 38 - 24 * a), (36 + 10 * a, 38 - 24 * a)], "#FFFFFF", 0.8, 0.7)
        i.line([(1.5 + 34.5 * a, 38), (11.5 + 34.5 * a, 14)], "#FFFFFF", 0.8, 0.7)
    i.path("M8 34 C13 14 19 38 25.5 28.5", "none", b[4], 3.2)
    i.path("M8 33.6 C13 13.6 19 37.6 25.5 28.1", "none", C["orange"][2], 1.9)
    g = C["gold"]
    o = C["orange"]
    r = C["red"]
    i.poly([(27, 32), (33, 29.5), (45, 12), (42, 12)], "#04102E", o=0.28)
    i.poly([(25.6, 24), (38.2, 4.8), (41, 6.6), (28.4, 25.8)], g[0])
    i.poly([(28.4, 25.8), (41, 6.6), (43.4, 8.2), (30.8, 27.4)], g[2])
    i.poly([(30.8, 27.4), (43.4, 8.2), (45.6, 9.6), (33, 28.8)], g[4])
    i.poly(
        [(25.6, 24), (33, 28.8), (24.4, 32.4)],
        i.grad(["#FFF3DD", "#E8B777"], (25, 26), (31, 30)),
        o[5],
        0.8,
    )
    i.poly([(24.9, 29), (27.6, 31), (24.4, 32.4)], "#101C3A")
    i.poly(
        [(38.2, 4.8), (39.3, 3.1), (46.7, 7.9), (45.6, 9.6)],
        i.grad(["#FFFFFF", "#8FA3BF", "#E6EEF8"], (38, 4), (46, 9)),
        "#33415C",
        0.7,
    )
    i.poly(
        [(39.3, 3.1), (41, 0.7), (48 - 0.4, 5.2), (46.7, 7.9)],
        i.grad([r[1], r[2], r[4]], (40, 2), (47, 7)),
        r[5],
        0.8,
    )
    i.poly([(25.6, 24), (38.2, 4.8), (45.6, 9.6), (33, 28.8)], "none", g[5], 0.95)
    return i


def plane() -> Icon:
    """Draw a reference plane."""
    i = Icon()
    p = C["purple"]
    i.poly(
        [(5, 43), (16, 19), (48, 19), (37, 43)], fade(i, "#04102E", 0.5, 0.08, (12, 43), (32, 19))
    )
    q = [(2, 37), (13.5, 10), (46, 10), (34.5, 37)]
    i.poly([(x, y + 2) for x, y in q], p[4], p[5], 1)
    i.poly(q, i.grad([p[0], p[1], p[2], p[3]], q[1], q[3]), p[5], 1)
    i.poly(
        [(2, 37), (13.5, 10), (25, 10), (9, 37)], fade(i, "#FFFFFF", 0.85, 0.15, (13, 10), (9, 37))
    )
    i.line([(7.8, 23.5), (40.2, 23.5)], "#FFFFFF", 1, 0.7)
    i.line([(18.3, 37), (29.8, 10)], "#FFFFFF", 1, 0.7)
    o = C["orange"]
    i.ell(24.4, 24.6, 3.8, 3.8, "#1E0A50", o=0.35)
    i.ell(24, 23.5, 3.6, 3.6, i.grad([o[1], o[2], o[4]], (21, 20), (27, 27)), o[5], 0.9)
    i.ell(22.9, 22.3, 1.1, 0.9, "#FFFFFF")
    return i
