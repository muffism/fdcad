"""The solid under an equal slope roof (D2996, for ``roof``).

A point of the roof is ``rise`` times its distance to the nearest outline piece above
the sketch. The solid is the outline's prism less, for every piece, the space above the
slope over that piece. A piece is a line or an arc; any other curve is followed with
short lines. Three things keep that cut quick and right:

- The cutter of a piece ends where a neighbour across an outside corner is nearer, along
  the line half way between the two. Without that all cutters cross each other over the
  middle, and a plain circle took minutes.
- Only an inside corner needs a cone, and only the part of it between the two pieces. A
  full cone touches both slopes along a line without crossing them, and the kernel then
  now and then loses a piece: a rectangle with a square courtyard came out 4 percent too
  large.
- The slope over an arc is a cone. Followed with short lines, a circle left loose chips
  between the arc and its lines, each a body of its own.

The volume is compared with one worked out from the outline without the kernel, and a
result that does not match is made in another way or refused. No Qt.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

Array = NDArray[np.float64]
#: Ends of outline pieces nearer than this (mm) are one corner.
SAME = 1e-5
#: Points along a piece, and round an inside corner, where the reach of the slope is
#: worked out.
FEET = 200
#: Arcs are followed with lines over at most this angle to tell inside from outside.
ARC_STEP = math.radians(5)
#: Cells of the grid that finds the deepest point, along each side of the outline's box.
CELLS = 120
#: Points times pieces worked on in one step. Many small steps are quick on their own, but
#: each waits for Python's lock while the window is busy: 0.2 s became 10 s (D2996).
BATCH = 2_000_000
#: The solid may differ this much (part of the volume) from the volume worked out.
VOLUME_MATCH = 0.002


class RoofShapeError(Exception):
    """The kernel gave no roof, or a wrong one."""


@dataclass(frozen=True)
class Arc:
    """An arc of the outline: ``sweep`` counter clockwise from ``start`` (radians).
    ``inward``: the area lies on the side of the centre."""

    centre: tuple[float, float]
    radius: float
    start: float
    sweep: float
    inward: bool = True

    def point(self, turn: float) -> Array:
        """The point at that angle."""
        return np.array(self.centre) + self.radius * np.array([math.cos(turn), math.sin(turn)])

    @property
    def ends(self) -> list[tuple[Array, Array, Array]]:
        """Each end, the direction along the arc from there, and the normal into the area.
        A full circle has none."""
        if self.sweep > 2 * math.pi - 1e-9:
            return []
        out = []
        for turn, way in ((self.start, 1.0), (self.start + self.sweep, -1.0)):
            radial = np.array([math.cos(turn), math.sin(turn)])
            along = np.array([-radial[1], radial[0]]) * way
            out.append((self.point(turn), along, -radial if self.inward else radial))
        return out


@dataclass(frozen=True)
class Corner:
    """Where pieces ``i`` and ``j`` meet (lines first, then arcs), with the normal of
    each there. ``inner``: the corner points into the area."""

    i: int
    j: int
    at: Array
    first: Array
    second: Array
    inner: bool


@dataclass(frozen=True)
class Outline:
    """Straight pieces ``a`` to ``b`` in the sketch plane, with the unit normal of each
    that points into the outline. ``bulge`` is how far the curve a piece stands for
    lies outside it at its middle: 0 for a line, negative when it lies inside."""

    a: Array
    b: Array
    normal: Array
    bulge: Array
    arcs: tuple[Arc, ...]
    #: All of the outline as short lines, to tell inside from outside, and how far these
    #: are from the arcs at most.
    loop: tuple[Array, Array]
    sag: float
    #: Keep the chips between a curve and its lines, as roofs before 1.0.1 have them.
    chips: bool

    @property
    def length(self) -> Array:
        """The length of each piece."""
        return _size(self.b - self.a)


def _size(vectors: Array) -> Array:
    out: Array = np.hypot(vectors[..., 0], vectors[..., 1])
    return out


def _inside(points: Array, a: Array, b: Array) -> NDArray[np.bool_]:
    """Which points lie inside the closed loops made of the pieces (even odd rule)."""
    sloped = a[:, 1] != b[:, 1]
    a, b = a[sloped], b[sloped]
    lean = (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    start = a[:, 0] - a[:, 1] * lean
    out: NDArray[np.bool_] = np.zeros(len(points), bool)
    size = max(1, BATCH // max(1, len(a)))
    for k in range(0, len(points), size):
        x, y = points[k : k + size, :1], points[k : k + size, 1:]
        crossed = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < start + y * lean)
        out[k : k + size] = np.count_nonzero(crossed, axis=1) % 2 == 1
    return out


def outline(
    pieces: Sequence[tuple[tuple[float, float], tuple[float, float], tuple[float, float] | None]],
    arcs: Sequence[Arc] = (),
    chips: bool = False,
) -> Outline:
    """The outline of ``(start, end, middle)`` pieces, where ``middle`` is the point half
    way on the curve, None for a line, and of arcs (the side of each is found here).
    Pieces with no length are left out."""
    kept = [p for p in pieces if math.dist(p[0], p[1]) > 1e-9]
    a = np.array([p[0] for p in kept], float).reshape(-1, 2)
    b = np.array([p[1] for p in kept], float).reshape(-1, 2)
    chords: list[tuple[Array, Array]] = [(a, b)]
    sag = 0.0
    for arc in arcs:
        steps = max(8, math.ceil(arc.sweep / ARC_STEP))
        points = np.array([arc.point(arc.start + arc.sweep * k / steps) for k in range(steps + 1)])
        chords.append((points[:-1], points[1:]))
        sag = max(sag, arc.radius * (1 - math.cos(arc.sweep / steps / 2)))
    # Rounded: where two pieces meet, the last digits of the corner differ, and a point at
    # just that height would count one piece too many or too few.
    loop = (
        np.round(np.concatenate([c[0] for c in chords]), 9),
        np.round(np.concatenate([c[1] for c in chords]), 9),
    )
    along = b - a
    length = _size(along)
    normal = np.stack([-along[:, 1], along[:, 0]], axis=1) / length[:, None]
    middle = (a + b) / 2 + normal * (1e-4 * length)[:, None]
    normal[~_inside(middle, *loop)] *= -1
    bulge = [
        0.0 if p[2] is None else -float((np.array(p[2]) - a[k]) @ normal[k])
        for k, p in enumerate(kept)
    ]
    sided = []
    for arc, (starts, ends) in zip(arcs, chords[1:], strict=True):
        half = (starts[0] + ends[0]) / 2
        toward = (np.array(arc.centre) - half) * 1e-4
        sided.append(replace(arc, inward=bool(_inside((half + toward)[None], *loop)[0])))
    return Outline(a, b, normal, np.array(bulge, float), tuple(sided), loop, sag, chips)


def deepest(line: Outline) -> float:
    """No point inside the outline is farther than this from its edge."""
    starts, stops = line.loop
    ends = np.concatenate([starts, stops])
    low, high = ends.min(axis=0), ends.max(axis=0)
    step = (high - low) / CELLS
    axes = [low[k] + (np.arange(CELLS) + 0.5) * step[k] for k in (0, 1)]
    points = np.stack(np.meshgrid(*axes), axis=-1).reshape(-1, 2)
    points = points[_inside(points, starts, stops)]
    cell = float(np.hypot(*step)) + line.sag
    if not len(points):
        return cell
    along = stops - starts
    square = (along**2).sum(axis=1)
    away = 0.0
    size = max(1, BATCH // len(starts))
    for k in range(0, len(points), size):
        to = points[k : k + size, None] - starts
        t = np.clip((to * along).sum(axis=2) / square, 0.0, 1.0)
        away = max(away, float(_size(to - t[..., None] * along).min(axis=1).max()))
    return away + cell


def _reach(line: Outline, skip: list[int], feet: Array, ways: Array, most: float) -> Array:
    """How far from each foot, straight along its way, no piece is nearer than the foot
    (at most ``most``): the radius of the largest circle on that foot. ``skip``: pieces
    the feet lie on."""
    others = np.array([k not in skip for k in range(len(line.a))], bool)
    a, b = line.a[others], line.b[others]
    arcs = [arc for k, arc in enumerate(line.arcs) if len(line.a) + k not in skip]
    points = np.array([end[0] for arc in line.arcs for end in arc.ends]).reshape(-1, 2)
    reach: Array = np.full(len(feet), most)
    with np.errstate(divide="ignore", invalid="ignore"):
        for ends in (a, b, points):  # the circle grows until it meets the end of a piece
            to = ends[None] - feet[:, None]
            ahead = (to * ways[:, None]).sum(axis=2)
            r = np.where(ahead > 1e-9, (to**2).sum(axis=2) / (2 * ahead), np.inf)
            reach = np.minimum(reach, r.min(axis=1, initial=np.inf))
        along = b - a  # or the inside of a line
        square = (along**2).sum(axis=1)
        m = np.stack([-along[:, 1], along[:, 0]], axis=1) / np.sqrt(square)[:, None]
        gap = ((feet[:, None] - a[None]) * m[None]).sum(axis=2)
        m = np.where(gap[..., None] < 0, -m[None], m[None])
        closing = 1 - (m * ways[:, None]).sum(axis=2)  # 0 for a piece straight behind
        r = np.where(closing > 1e-12, np.abs(gap) / closing, np.inf)
        centre = feet[:, None] + r[..., None] * ways[:, None]
        on = ((centre - a[None]) * along[None]).sum(axis=2) / square
        r = np.where((on > 0) & (on < 1) & (np.abs(gap) > 1e-9), r, np.inf)
        reach = np.minimum(reach, np.nan_to_num(r, nan=np.inf).min(axis=1, initial=np.inf))
        if arcs:  # or an arc: from within its circle, or from outside it
            from_centre = feet[:, None] - np.array([arc.centre for arc in arcs])
            radius = np.array([arc.radius for arc in arcs])
            side = np.array([-1.0 if arc.inward else 1.0 for arc in arcs])
            over = side * ((from_centre**2).sum(axis=2) - radius**2)
            closing = radius - side * (from_centre * ways[:, None]).sum(axis=2)
            r = np.where((over > 1e-9) & (closing > 1e-12), over / (2 * closing), np.inf)
            met = from_centre + r[..., None] * ways[:, None]
            turn = np.arctan2(met[..., 1], met[..., 0]) - np.array([arc.start for arc in arcs])
            on_arc = np.mod(turn, 2 * math.pi) <= np.array([arc.sweep for arc in arcs])
            r = np.where(on_arc & np.isfinite(r), r, np.inf)
            reach = np.minimum(reach, r.min(axis=1))
    return reach


def _tips(line: Outline, i: int, most: float) -> tuple[Array, Array]:
    """Where the slope over line ``i`` ends, for ``FEET`` points along it, and how far
    from the line that is."""
    t = ((np.arange(FEET) + 0.5) / FEET)[:, None]  # not at the ends: the reach is 0 there
    feet = line.a[i] * (1 - t) + line.b[i] * t
    ways = np.repeat(line.normal[i][None], FEET, axis=0)
    reach = _reach(line, [i], feet, ways, most)
    return feet + reach[:, None] * ways, reach


def area_moment(line: Outline) -> float:
    """The distance to the nearest edge summed over the area: the volume of the roof with
    a slope of 45 degrees. Over each piece and round each inside corner the reach is known
    point by point; a curve adds or takes the chip between it and its straight piece."""
    most = float(_size(np.ptp(np.concatenate(line.loop), axis=0)))
    parts = (np.arange(FEET) + 0.5) / FEET
    total = 0.0
    for i, length in enumerate(line.length):
        _points, reach = _tips(line, i, most)
        total += float((reach**2).sum()) / 2 * float(length) / FEET
    for k, arc in enumerate(line.arcs):
        turn = arc.start + parts * arc.sweep
        radial = np.stack([np.cos(turn), np.sin(turn)], axis=1)
        feet = np.array(arc.centre) + arc.radius * radial
        limit = arc.radius if arc.inward else most  # past the centre the far side is nearer
        ways = -radial if arc.inward else radial
        reach = _reach(line, [len(line.a) + k], feet, ways, limit)
        bend = -1.0 if arc.inward else 1.0
        strips = arc.radius * reach**2 / 2 + bend * reach**3 / 3
        total += float(strips.sum()) * arc.sweep / FEET
    for corner in _corners(line):
        if corner.inner and corner.i < corner.j:
            first, angle = _opening(corner)
            turn = math.atan2(first[1], first[0]) + parts * angle
            ways = np.stack([np.cos(turn), np.sin(turn)], axis=1)
            feet = np.repeat(corner.at[None], FEET, axis=0)
            reach = _reach(line, [corner.i, corner.j], feet, ways, most)
            total += float((reach**3).sum()) / 3 * angle / FEET
    chips = line.length * np.abs(line.bulge) * line.bulge * 4 / 15
    return total + float((chips if line.chips else np.minimum(chips, 0.0)).sum())


def _corners(line: Outline) -> list[Corner]:
    """Every corner, once from each of its two pieces. Pieces that go straight on, or
    run into an arc without a bend, have none."""
    ends: list[tuple[int, Array, Array, Array]] = []
    for i, (a, b) in enumerate(zip(line.a, line.b, strict=True)):
        along = (b - a) / line.length[i]
        ends += [(i, a, along, line.normal[i]), (i, b, -along, line.normal[i])]
    for k, arc in enumerate(line.arcs):
        ends += [(len(line.a) + k, *end) for end in arc.ends]
    if not ends:
        return []
    places = np.array([end[1] for end in ends])
    out = []
    for i, at, _along, normal in ends:
        for near in np.nonzero(_size(places - at) < SAME)[0]:
            j, _at, along, other = ends[int(near)]
            side = float(along @ normal)
            if j != i and abs(side) > (1e-9 if max(i, j) < len(line.a) else 1e-6):
                out.append(Corner(i, j, at, normal, other, side < 0))
    return out


def has_inside_corner(line: Outline) -> bool:
    """True when two pieces of the outline meet at a corner that points inward."""
    return any(corner.inner for corner in _corners(line))


def _opening(corner: Corner) -> tuple[Array, float]:
    """At an inside corner: the normal to start from, and the angle to turn, counter
    clockwise, to the other normal."""
    first, second = corner.first, corner.second
    if first[0] * second[1] - first[1] * second[0] < 0:
        first, second = second, first
    return first, math.acos(max(-1.0, min(1.0, float(first @ second))))


def _trimmed(area: list[Array], through: Array, away: Array) -> list[Array]:
    """The part of a convex area on the side of the line that ``away`` points from."""
    out: list[Array] = []
    for p, q in zip(area, area[1:] + area[:1], strict=True):
        dp, dq = float((p - through) @ away), float((q - through) @ away)
        if dp <= 1e-12:
            out.append(p)
        if (dp < -1e-12 and dq > 1e-12) or (dp > 1e-12 and dq < -1e-12):
            out.append(p + (q - p) * dp / (dp - dq))
    return out


def roof_solid(
    face: Any,
    line: Outline,
    rise: float,
    limit: float | None,
    place: Callable[[float, float, float], Any],
) -> Any:
    """The roof over ``face``. ``place`` gives the 3D point at x, y in the sketch plane
    and a height over it; ``limit`` cuts the roof flat. Raises ``RoofShapeError``.

    About one outline in twenty comes out of the kernel broken, or with a cutter missed,
    and which way works cannot be told before: all cutters in one call, the same one after
    the other, or cutters that are not trimmed. The first that matches is taken."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.gp import gp_Vec

    from fdcad.core.features.solids import solids
    from fdcad.core.occ import BRepAlgoAPI_Common, is_valid_shape

    deep, volume = deepest(line), rise * area_moment(line)
    height = rise * deep * 1.02
    up = gp_Vec(place(0, 0, 0), place(0, 0, 1))
    for trim, together in ((True, True), (True, False), (False, True)):
        shape = _cut(face, line, rise, deep, place, trim, together)
        if shape is not None and not line.chips and bool((line.bulge > 0).any()):
            shape = max(solids(shape), key=volume_of, default=None)
        if shape is None or not is_valid_shape(shape):
            continue
        if abs(volume_of(shape) - volume) > VOLUME_MATCH * volume:
            continue
        if limit is not None and limit < height:
            block = BRepPrimAPI_MakePrism(face, up.Multiplied(limit)).Shape()
            shape = BRepAlgoAPI_Common(shape, block).Shape()
        return shape
    raise RoofShapeError


def _cut(
    face: Any,
    line: Outline,
    rise: float,
    deep: float,
    place: Callable[[float, float, float], Any],
    trim: bool,
    together: bool,
) -> Any:
    """The prism over ``face`` less the space above every slope, or None."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.BRepPrimAPI import (
        BRepPrimAPI_MakeCone,
        BRepPrimAPI_MakePrism,
        BRepPrimAPI_MakeRevol,
    )
    from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Vec

    from fdcad.core.features.solids import FUZZY_TOLERANCE
    from fdcad.core.occ import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, ShapeList, shape_list

    height = rise * deep * 1.02
    up = gp_Vec(place(0, 0, 0), place(0, 0, 1))

    def flat(points: list[tuple[float, float, float]]) -> Any:
        polygon = BRepBuilderAPI_MakePolygon()
        for p in points:
            polygon.Add(place(*p))
        polygon.Close()
        return BRepBuilderAPI_MakeFace(polygon.Wire(), True).Face()

    def prism(points: list[tuple[float, float, float]], move: Any) -> Any:
        return BRepPrimAPI_MakePrism(flat(points), move).Shape()

    def widening(at: Array, first: Array, radius: float, angle: float) -> Any:
        """The space above a slope that rises away from a corner or an arc."""
        x, y = float(at[0]), float(at[1])
        point = place(x, y, 0)
        toward = gp_Dir(gp_Vec(point, place(x + float(first[0]), y + float(first[1]), 0)))
        axis = gp_Ax2(point, gp_Dir(up), toward)
        top = radius + height / rise
        if angle > 2 * math.pi - 1e-9:
            return BRepPrimAPI_MakeCone(axis, radius, top, height).Shape()
        return BRepPrimAPI_MakeCone(axis, radius, top, height, angle).Shape()

    corners = _corners(line)
    tools = ShapeList()
    for i, (a, b) in enumerate(zip(line.a, line.b, strict=True)):
        n, length = line.normal[i], float(line.length[i])
        # Between a curve and its straight piece the slope goes on behind the piece.
        back = max(0.0, float(line.bulge[i])) * 1.5
        area = [a - n * back, b - n * back, b + n * deep * 1.02, a + n * deep * 1.02]
        tips, _reaches = _tips(line, i, deep)
        for corner in corners:
            if corner.i != i or corner.inner or corner.j >= len(line.a) or not trim:
                continue
            away = n - corner.second
            away = away / np.hypot(*away)
            # Past a short neighbour this piece can be the nearest again: no trim then.
            if float(((tips - corner.at) @ away).max()) <= 1e-6 * max(deep, 1.0):
                area = _trimmed(area, corner.at, away)
        if len(area) < 3:
            continue
        along = (b - a) / length
        big = 2 * (length + deep)
        start = a - along * big
        far, top = start + n * deep * 1.5, rise * deep * 1.5
        side = [(*start, 0.0), (*far, top)]
        if back:
            behind = start - n * 2 * back
            side += [(*behind, top), (*behind, rise * 2 * back)]
        else:
            side += [(*start, top)]
        end = start + along * 2 * big
        slope = prism(
            [(float(x), float(y), float(z)) for x, y, z in side],
            gp_Vec(
                place(float(start[0]), float(start[1]), 0),
                place(float(end[0]), float(end[1]), 0),
            ),
        )
        column = prism(
            [(float(p[0]), float(p[1]), -1.0) for p in area], up.Multiplied(height + 1.0)
        )
        tools.Append(BRepAlgoAPI_Common(column, slope).Shape())
    for arc in line.arcs:
        first = np.array([math.cos(arc.start), math.sin(arc.start)])
        middle = np.array(arc.centre)
        if not arc.inward:
            tools.Append(widening(middle, first, arc.radius, arc.sweep))
            continue
        # Above the cone that rises to the middle of the arc.
        edge, near = arc.radius, max(0.0, arc.radius - height / rise)
        outer, inner = middle + first * edge, middle + first * near
        side = [(*outer, 0.0), (*inner, rise * (edge - near)), (*inner, height), (*outer, height)]
        if near > 0:
            side.pop(2)
        profile = flat([(float(x), float(y), float(z)) for x, y, z in side])
        axis = gp_Ax1(place(float(middle[0]), float(middle[1]), 0), gp_Dir(up))
        whole = arc.sweep > 2 * math.pi - 1e-9
        turned = (
            BRepPrimAPI_MakeRevol(profile, axis)
            if whole
            else BRepPrimAPI_MakeRevol(profile, axis, arc.sweep)
        )
        tools.Append(turned.Shape())
    for corner in corners:  # a cone between the two pieces
        if corner.inner and corner.i < corner.j:
            start_at, angle = _opening(corner)
            tools.Append(widening(corner.at, start_at, 0.0, angle))
    solid: Any = BRepPrimAPI_MakePrism(face, up.Multiplied(height)).Shape()
    if together:
        rounds = [tools]
    else:
        rounds = []
        for tool in shape_list(tools):
            one = ShapeList()
            one.Append(tool)
            rounds.append(one)
    for each in rounds:
        args = ShapeList()
        args.Append(solid)
        cut = BRepAlgoAPI_Cut()
        cut.SetArguments(args)
        cut.SetTools(each)
        cut.SetFuzzyValue(FUZZY_TOLERANCE)
        cut.Build()
        if not cut.IsDone():
            return None
        solid = cut.Shape()
    return solid


def volume_of(shape: Any) -> float:
    """The volume the kernel gives for a shape."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return abs(float(props.Mass()))
