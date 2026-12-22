"""Classic drawings with distinct geometry."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from . import classic
from .classic import (
    C,
    Icon,
    arrow,
    bevel,
    glass,
    glow,
    palette,
    pocket,
    poly,
    rp,
    sheet,
    solid,
    theme,
    tube,
)
from .commands import Commands
from .features import Features
from .shapes import Icon as Base
from .shapes import Point, Points, pr
from .sketch_view import SketchView


def render(icons: dict[str, Base]) -> None:
    """Replace the drawings that have a separate Classic shape."""
    commands = Commands(classic, icons)
    features = Features(classic, icons)
    sketches = SketchView(classic, icons)

    def own(
        name: str, shadow: bool = True, **k: str
    ) -> Callable[[Callable[[Icon], None]], Callable[[Icon], None]]:

        def deco(fn: Callable[[Icon], None]) -> Callable[[Icon], None]:
            theme(**{"mint": "green", "amber": "orange", "indigo": "teal", **k})
            i = Icon()
            commands.i = features.i = sketches.i = i
            if shadow:
                glow(i, 24, 42, 22, 5.5)
            fn(i)
            icons[name] = i
            return fn

        return deco

    def cap(i: Icon, c: str, x: float, y: float, rx: float, ry: float) -> None:
        h, light, m, _d, _k, ln = C[c]
        Base.ell(
            i,
            x,
            y,
            rx,
            ry,
            i.grad([h, light, m, light], (x - rx, y - ry), (x + rx, y + ry)),
            ln,
            0.95,
        )

    @own("feature.revolved_cut")
    def feature_revolved_cut(i: Icon) -> None:
        r = C["red"]
        tube(i, "blue", 24, 32, 19.5, 7, 5.5)
        Base.ell(i, 24, 32, 13, 4.6, i.grad([r[5], r[4], r[2]], (11, 0), (37, 0)), r[5], 1)
        tube(i, "red", 24, 20.5, 11.5, 4.3, 11)
        Base.ell(i, 24, 20.5, 5.6, 2.1, i.grad([r[5], r[4], r[2]], (18, 0), (30, 0)), r[5], 0.8)
        d = "M42.5 {} A19 10 0 0 0 14 {}"
        for c, w, dy in (
            (r[5], 7, 1.2),
            (r[4], 5.4, 1.2),
            (r[5], 5.6, 0),
            (r[2], 4, 0),
            (r[1], 2.2, -0.5),
            ("#FFFFFF", 0.8, -0.9),
        ):
            Base.path(i, d.format(18 + dy, 8 + dy), "none", c, w)
        poly(i, [(15.5, 0.8), (2.5, 12.2), (17.2, 15)], "red", 0.8)

    @own("feature.offset_body")
    def feature_offset_body(i: Icon) -> None:
        solid(i, "gold", 7, 7, -7, 5, 24, 25)
        project = pr(24, 24)
        a, z, b = (12.5, 11, -12)
        for q in (
            [project(-a, -a, z), project(a, -a, z), project(a, a, z), project(-a, a, z)],
            [project(-a, a, z), project(a, a, z), project(a, a, b), project(-a, a, b)],
            [project(a, a, z), project(a, -a, z), project(a, -a, b), project(a, a, b)],
        ):
            glass(i, q, "purple", 0.27)

    @own("feature.drain_holes")
    def feature_drain_holes(i: Icon) -> None:
        solid(i, "blue", 13.2, 13.2, -15, 0, 22, 16.5)
        pocket(i, "steel", 10.2, 11, 22, 16.4)
        r = C["red"]
        Base.ell(i, 11.5, 31.5, 4.4, 5.4, i.grad([r[4], r[2]], (8, 26), (16, 37)), r[5], 1)
        Base.ell(i, 12.6, 32.2, 2.8, 3.9, "#3A0500")
        commands.mark("drop", 36.5, 35.5, 0.5, "glass")

    @own("tools.material")
    def tools_material(i: Icon) -> None:
        solid(i, "gold", 13.7, 13.7, -15, 0, 24, 17.5)
        project = pr(24, 17.5)
        for c, q in (
            (
                "blue",
                [
                    project(-13.7, 13.7),
                    project(13.7, 13.7),
                    project(13.7, 13.7, -15),
                    project(-13.7, 13.7, -15),
                ],
            ),
            (
                "steel",
                [
                    project(13.7, 13.7),
                    project(13.7, -13.7),
                    project(13.7, -13.7, -15),
                    project(13.7, 13.7, -15),
                ],
            ),
        ):
            _h, light, m, d, _k, _ln = C[c]
            i.path(rp(q, 0.8), i.grad([light, m, d], q[0], q[2]))

    @own("file.mirror_part")
    def file_mirror_part(i: Icon) -> None:
        solid(i, "blue", 6.4, 6.4, -9, 8, 10.8, 25)
        solid(i, "gold", 6.4, 6.4, -9, 8, 37.2, 25)
        poly(i, [(21.2, 9), (26.8, 3), (26.8, 39), (21.2, 45)], "purple", 0.8, sh=(0.4, 0.6))

    def page(i: Icon, c: str = "blue") -> None:
        commands.mark("page", 24, 24, 1, c)

    @own("file.close")
    def file_close(i: Icon) -> None:
        page(i)
        commands.mark("x", 24, 29, 0.58, "red")

    @own("file.open_view_only", blue="gold", indigo="orange")
    def file_open_view_only(i: Icon) -> None:
        commands.shape("orange", 3, 38, 3, 6, 19, 6, 24, 11, 41, 11, 41, 38, r=4)
        commands.rect("slate", 7, 15, 32, 17)
        commands.shape("gold", 2, 41, 9, 19, 47, 19, 40, 41, r=4)
        theme()
        commands.mark("eye", 26, 30, 0.66)

    def eye(i: Icon) -> None:
        """Draw a visibility symbol."""
        b = C["blue"]
        Base.path(
            i,
            "M2 23Q24 -9 46 23Q24 55 2 23Z",
            i.grad(["#FFFFFF", "#FFFFFF", b[1]], (24, 8), (24, 39)),
            b[5],
            1.2,
        )
        i.path("M3.5 22.5Q24 -7 44.5 22.5", "none", i.grad([b[2], b[3]], (4, 8), (44, 24)), 3.6)
        i.ell(24, 23.5, 10.5, 10.5, i.grad([b[1], b[2], b[4]], (18, 14), (30, 33)))
        Base.ell(i, 24, 23.5, 4.6, 4.6, "#0A1730")
        Base.ell(i, 20.8, 19.6, 2.9, 2.4, "#FFFFFF")

    @own("context.show")
    def context_show(i: Icon) -> None:
        eye(i)

    @own("context.hide")
    def context_hide(i: Icon) -> None:
        eye(i)
        commands.line("red", "M8 41L40 6", 6)

    def bent(
        i: Icon,
        run: Sequence[tuple[str, Points]],
        b: float = 11,
        cx: float = 24,
        cy: float = 26,
        t: float = 2.6,
    ) -> None:
        """Extrude the joined sections along the y axis."""
        project = pr(cx, cy)
        pts: list[Point] = []
        for _, q in run:
            pts += q if not pts else q[1:]
        n = len(pts)
        off = []
        for index in range(n):
            a, z = (pts[max(index - 1, 0)], pts[min(index + 1, n - 1)])
            length = math.dist(a, z)
            off.append(
                (
                    pts[index][0] + (z[1] - a[1]) / length * t,
                    pts[index][1] - (z[0] - a[0]) / length * t,
                )
            )
        at = 0
        items = []
        for c, q in run:
            count = len(q)
            left, bottom = (pts[at : at + count], off[at : at + count])
            at += count - 1
            items.append((sum((x + z for x, z in left)) / count, c, left, bottom))
        for _, c, left, bottom in sorted(items, key=lambda v: v[0]):
            h, light, m, d, k, ln = palette(c)
            nx = -(left[-1][1] - left[0][1])
            nz = left[-1][0] - left[0][0]
            visible = left if nx + nz > 0 else bottom
            q = [project(x, -b, z) for x, z in visible] + [
                project(x, b, z) for x, z in visible[::-1]
            ]
            st = (
                [light, h, m]
                if len(left) > 2
                else [h, light, m]
                if abs(nz) > abs(nx)
                else [m, m, d]
            )
            Base.path(
                i,
                rp(q, 0.2),
                i.grad(
                    st,
                    project(visible[0][0], 0, visible[0][1]),
                    project(visible[-1][0], 0, visible[-1][1]) if len(left) > 2 else q[-2],
                ),
                ln,
                1,
            )
            if len(left) == 2:
                bevel(i, q)
            q = [project(x, b, z) for x, z in left] + [project(x, b, z) for x, z in bottom[::-1]]
            Base.path(
                i,
                rp(q, 0.2),
                i.grad([m, d, k], q[0], q[m_] if (m_ := (len(left) - 1)) else q[1]),
                ln,
                1,
            )
            e = (left[-1], bottom[-1], left[-2]) if left[-1] == pts[-1] else None
            if e and e[0][0] - e[2][0] + (e[0][1] - e[2][1]) > 0:
                Base.path(
                    i,
                    rp(
                        [
                            project(e[0][0], -b, e[0][1]),
                            project(e[0][0], b, e[0][1]),
                            project(e[1][0], b, e[1][1]),
                            project(e[1][0], -b, e[1][1]),
                        ],
                        0.2,
                    ),
                    i.grad([d, k], project(e[0][0], -b, e[0][1]), project(e[0][0], b, e[0][1])),
                    ln,
                    1,
                )

    def arc(cx: float, cz: float, r: float, a0: float, a1: float, n: int = 9) -> list[Point]:
        return [
            (
                cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
                cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)),
            )
            for k in range(n + 1)
        ]

    def flange(i: Icon, wall: str, bend: str, base: str, **k: float) -> None:
        bent(
            i,
            [
                (wall, [(-13, 18), (-13, 4)]),
                (bend, arc(-9, 4, 4, 180, 270)),
                (base, [(-9, 0), (13, 0)]),
            ],
            **k,
        )

    def isoarrow(
        i: Icon,
        x0: float,
        x1: float,
        y: float,
        z: float,
        c: str = "green",
        cx: float = 24,
        cy: float = 26,
        w: float = 2.6,
        hd: float = 6,
    ) -> None:
        project = pr(cx, cy)
        s = 1 if x1 > x0 else -1
        n = x1 - s * 7
        poly(
            i,
            [
                project(x0, y - w, z),
                project(n, y - w, z),
                project(n, y - hd, z),
                project(x1, y, z),
                project(n, y + hd, z),
                project(n, y + w, z),
                project(x0, y + w, z),
            ],
            c,
            0.6,
            sh=(0.4, 1.8),
        )

    @own("feature.edge_flange")
    def feature_edge_flange(i: Icon) -> None:
        flange(i, "gold", "gold", "blue", cy=28)

    @own("feature.insert_bends")
    def feature_insert_bends(i: Icon) -> None:
        bent(
            i,
            [
                ("blue", [(-14, 18), (-14, 8)]),
                ("orange", arc(-6, 8, 8, 180, 270)),
                ("blue", [(-6, 0), (13, 0)]),
            ],
            cy=28,
        )

    @own("feature.hem")
    def feature_hem(i: Icon) -> None:
        bent(
            i,
            [
                ("gold", [(3, 9), (-9, 9)]),
                ("gold", arc(-9, 4.5, 4.5, 90, 270)),
                ("blue", [(-9, 0), (14, 0)]),
            ],
            cy=25,
            t=2.4,
        )

    @own("feature.jog")
    def feature_jog(i: Icon) -> None:
        bent(
            i,
            [
                ("blue", [(-15, 13), (-4, 13)]),
                ("gold", [(-4, 13), (3, 0)]),
                ("blue", [(3, 0), (14, 0)]),
            ],
            cy=26,
        )

    @own("feature.bend")
    def feature_bend(i: Icon) -> None:
        bent(
            i,
            [
                ("blue", [(-14, 12), (-3, 12)]),
                ("gold", arc(-3, 2, 10, 90, 0)),
                ("blue", [(7, 2), (7, -9)]),
            ],
            b=8,
            cx=25,
            cy=26,
            t=7,
        )

    @own("feature.fold")
    def feature_fold(i: Icon) -> None:
        flange(i, "gold", "gold", "blue", cy=28)
        g = C["green"]
        for c, w, dy in ((g[5], 6.2, 0.9), (g[4], 4.4, 0.9), (g[2], 3.4, 0), (g[1], 1.4, -0.5)):
            Base.path(i, f"M39 {27 + dy} Q41 {13 + dy} 28 {12 + dy}", "none", c, w)
        poly(i, [(29, 5), (18.5, 12.5), (29.5, 19)], "green", 0.8, sh=(0.6, 1.2))

    @own("feature.gusset")
    def feature_gusset(i: Icon) -> None:
        flange(i, "blue", "blue", "blue", cy=28)
        project = pr(24, 28)
        o = C["orange"]
        q = [project(-12.6, -2, 14), project(-12.6, -2, 0), project(5, -2, 0)]
        w = [project(-12.6, 4, 14), project(-12.6, 4, 0), project(5, 4, 0)]
        Base.path(
            i, rp([q[0], q[2], w[2], w[0]], 0.3), i.grad([o[0], o[1], o[2]], q[0], w[2]), o[5], 1
        )
        Base.path(i, rp(w, 0.3), i.grad([o[2], o[3]], w[0], w[2]), o[5], 1)

    def walls(
        i: Icon, c: str, gap: float = 0, hgt: float = 14, cy: float = 27, a: float = 12.5
    ) -> None:
        project = pr(24, cy)
        h, light, m, d, _k, ln = palette(c)
        u = 2.2
        walls_to_draw: tuple[tuple[Callable[..., Point], str, str], ...] = (
            (lambda s, z, e=0: project(-a + e, s, z), light, m),
            (lambda s, z, e=0: project(s, -a + e, z), m, d),
        )
        for f, g1, g2 in walls_to_draw:
            q = [f(-a + gap, 0, u), f(a, 0, u), f(a, hgt, u), f(-a + gap, hgt, u)]
            Base.path(i, rp(q, 0.2), i.grad([g1, g2], q[3], q[1]), ln, 1)
            q = [f(-a + gap, hgt, u), f(a, hgt, u), f(a, hgt), f(-a + gap, hgt)]
            Base.path(i, rp(q, 0.2), h, ln, 0.9)
            q = [f(a, 0, u), f(a, hgt, u), f(a, hgt), f(a, 0)]
            Base.path(i, rp(q, 0.2), d, ln, 0.9)

    @own("feature.miter_flange")
    def feature_miter_flange(i: Icon) -> None:
        solid(i, "blue", 12.5, 12.5, -3, 0, 24, 29)
        walls(i, "gold", cy=29, hgt=15)

    @own("feature.sheet_corner_relief")
    def feature_sheet_corner_relief(i: Icon) -> None:
        solid(i, "blue", 12.5, 12.5, -3, 0, 24, 29)
        walls(i, "blue", gap=9, cy=29, hgt=15)
        r = C["red"]
        Base.ell(i, 24, 20.5, 7.4, 4.6, i.grad([r[5], r[3], r[1]], (16, 0), (32, 0)), r[5], 1)
        Base.ell(i, 24, 21.6, 5.4, 3, "#3A0500")

    @own("feature.edit_bends", amber="gold", violet="pink", indigo="dark")
    def feature_edit_bends(i: Icon) -> None:
        flange(i, "gold", "gold", "blue", cx=21, cy=27)
        commands.mark("pen", 34.5, 30.5, 0.62)

    @own("feature.extend_wall")
    def feature_extend_wall(i: Icon) -> None:
        bent(
            i,
            [
                ("blue", [(-16, 16), (-16, 0)]),
                ("blue", [(-16, 0), (1, 0)]),
                ("gold", [(1, 0), (14, 0)]),
            ],
            b=9,
            cx=23,
            cy=25,
        )
        isoarrow(i, -7, 14, 0, 5, cx=24, cy=24)

    @own("feature.flatten")
    def feature_flatten(i: Icon) -> None:
        bent(
            i, [("gold", [(-7, 9), (-7, 0)]), ("blue", [(-7, 0), (7, 0)])], b=6.5, cx=16, cy=16, t=2
        )
        bent(
            i,
            [("gold", [(-13, 0), (-4, 0)]), ("blue", [(-4, 0), (12, 0)])],
            b=8,
            cx=22,
            cy=35,
            t=2.2,
        )
        arrow(i, 39, 4, 24, "green", 2.6, 6.2)

    @own("feature.inlay")
    def feature_inlay(i: Icon) -> None:
        solid(i, "blue", 13.4, 13.4, -5, 0, 24, 29)
        pocket(i, "teal", 9, 6, 24, 29)
        r = features.regular
        poly(i, r(24, 13.5, 12.5, 5, -1.57), "gold", 0.8, sh=(0.6, 3))

    @own("context.edit_sketch", amber="gold", violet="pink", indigo="dark")
    def context_edit_sketch(i: Icon) -> None:
        sheet(i, "slate", [(1, 38), (11, 11), (45, 11), (35, 38)], 2)
        theme()
        sketches.line("M10 32L16.5 17H34L28.5 32Z", "blue", 3.6)
        theme(amber="gold", violet="pink", indigo="dark")
        commands.mark("pen", 35, 29, 0.66)

    @own("graph.editor")
    def graph_editor(i: Icon) -> None:
        theme()
        sketches.line("M14 11C26 11 22 23 34 23", "steel", 3.4)
        sketches.line("M14 36C26 36 22 25 34 24", "steel", 3.4)
        for x, y, c in ((2, 4, "blue"), (2, 29, "purple"), (29, 15, "orange")):
            sketches.shape([(x, y), (x + 16, y), (x + 16, y + 14), (x, y + 14)], c, 3)
            Base.path(i, f"M{x + 4} {y + 5.5}H{x + 12}", "none", "#FFFFFF", 2.6)

    @own("sketch.insert_dxf")
    def sketch_insert_dxf(i: Icon) -> None:
        theme()
        sketches.shape([(5, 3), (26, 3), (37, 14), (37, 43), (5, 43)], "slate", 4)
        sketches.shape([(25, 3), (38, 15), (25, 15)], "purple")
        sketches.line("M14 36V23H28V32H43", "blue", 4.6)
        sketches.dot(14, 36, 4.4, "orange")
        sketches.dot(43, 32, 4.4, "orange")

    @own("view.hide_show")
    def view_hide_show(i: Icon) -> None:
        solid(i, "gold", 8.4, 8.4, -9, 8, 16, 27.5)
        project = pr(33, 17)
        a, z, b = (8, 7, -9)
        for q in (
            [project(-a, -a, z), project(a, -a, z), project(a, a, z), project(-a, a, z)],
            [project(-a, a, z), project(a, a, z), project(a, a, b), project(-a, a, b)],
            [project(a, a, z), project(a, -a, z), project(a, -a, b), project(a, a, b)],
        ):
            glass(i, q, "glass", 0.5)
