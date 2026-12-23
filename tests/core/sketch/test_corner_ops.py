"""Sketch fillet and chamfer on small sketches of our own (PHASE2_SPEC P2.8 items 6, 7)."""

from __future__ import annotations

import itertools
import math

import pytest

from fdcad.core.document.model import Param
from fdcad.core.sketch.model import Arc, Line, Point, Sketch
from fdcad.core.sketch.ops.corner import (
    CornerError,
    NeedsConfirmError,
    chamfer,
    fillet,
    lines_at,
)
from fdcad.core.sketch.ops.geom import geo
from fdcad.core.sketch.solver import SketchStatus, measure, solve


def _l() -> tuple[Sketch, str, str]:
    """Lines (20,0)-(0,0) and (0,0)-(0,20), joined at the origin corner."""
    sk = Sketch()
    a = sk.add_line(20, 0, 0, 0)
    b = sk.add_line(0, 0, 0, 20)
    la, lb = sk.entities[a], sk.entities[b]
    assert isinstance(la, Line) and isinstance(lb, Line)
    sk.relate("coincident", la.p2, lb.p1)
    sk.relate("horizontal", a)
    sk.relate("vertical", b)
    return sk, a, b


def _ends(sk: Sketch, lid: str) -> tuple[tuple[float, float], tuple[float, float]]:
    line = sk.entities[lid]
    assert isinstance(line, Line)
    return sk.xy(line.p1), sk.xy(line.p2)


def test_fillet_two_lines() -> None:
    sk, a, b = _l()
    res = fillet(sk, a, (10, 0), b, (0, 10), 5.0)
    assert _ends(sk, a)[1] == pytest.approx((5, 0))
    assert _ends(sk, b)[0] == pytest.approx((0, 5))
    arc = sk.entities[res.curve]
    assert isinstance(arc, Arc)
    g = geo(sk, res.curve)
    assert g.r == pytest.approx(5) and g.a == pytest.approx((5, 5))
    assert g.sweep == pytest.approx(math.pi / 2)
    tangents = [r for r in sk.relations if r.type == "tangent"]
    assert len(tangents) == 2
    assert [d.type for d in sk.dimensions] == ["radius"]
    out = solve(sk)
    assert out.solved and out.status is not SketchStatus.OVER and not out.redundant


def test_fillet_too_large_names_the_largest() -> None:
    sk, a, b = _l()
    with pytest.raises(CornerError, match="largest that fits is 20"):
        fillet(sk, a, (10, 0), b, (0, 10), 25.0)


def test_fillet_keeps_corner_dimensions_on_a_construction_point() -> None:
    sk, a, b = _l()
    origin = sk.add_point(-10, -10, construction=True)
    line_a = sk.entities[a]
    assert isinstance(line_a, Line)
    sk.dimension("distance", [origin, line_a.p2], Param("14.14", 14.142))
    res = fillet(sk, a, (10, 0), b, (0, 10), 5.0)
    pid = res.corner_point
    assert pid is not None and isinstance(sk.entities[pid], Point)
    assert sk.xy(pid) == pytest.approx((0, 0))
    assert sk.dimensions[0].entities == [origin, pid]
    assert any(r.type == "intersection" and r.entities == [pid, a, b] for r in sk.relations)
    assert solve(sk).solved


def test_fillet_without_keep_asks_first() -> None:
    sk, a, b = _l()
    line_a = sk.entities[a]
    assert isinstance(line_a, Line)
    sk.dimension("distance", [line_a.p1, line_a.p2], Param("20", 20))
    with pytest.raises(NeedsConfirmError):
        fillet(sk, a, (10, 0), b, (0, 10), 5.0, keep_corner=False)
    res = fillet(sk, a, (10, 0), b, (0, 10), 5.0, keep_corner=False, force=True)
    assert res.corner_point is None
    assert len(res.report.dimensions) == 1


def test_later_fillets_can_get_equal() -> None:
    sk = Sketch()
    pts = [(0, 0), (30, 0), (30, 20), (0, 20)]
    lines = [sk.add_line(*pts[i], *pts[(i + 1) % 4]) for i in range(4)]
    first = fillet(sk, lines[0], (15, 0), lines[1], (30, 10), 3.0)
    second = fillet(
        sk, lines[1], (30, 10), lines[2], (15, 20), 3.0, dimension=False, equal_to=first.curve
    )
    assert any(
        r.type == "equal" and r.entities == [second.curve, first.curve] for r in sk.relations
    )
    assert len(sk.dimensions) == 1


def test_fillet_lines_that_do_not_touch() -> None:
    sk = Sketch()
    a = sk.add_line(5, 0, 20, 0)
    b = sk.add_line(0, 5, 0, 20)
    fillet(sk, a, (10, 0), b, (0, 10), 2.0)
    assert _ends(sk, a)[0] == pytest.approx((2, 0))


def test_parallel_lines_are_refused() -> None:
    sk = Sketch()
    a = sk.add_line(0, 0, 10, 0)
    b = sk.add_line(0, 5, 10, 5)
    with pytest.raises(CornerError, match="parallel"):
        fillet(sk, a, (5, 0), b, (5, 5), 1.0)


def test_lines_at_a_corner_point() -> None:
    sk, a, b = _l()
    line_a = sk.entities[a]
    assert isinstance(line_a, Line)
    assert sorted(lines_at(sk, line_a.p2)) == sorted([a, b])


def test_chamfer_distance_distance() -> None:
    sk, a, b = _l()
    res = chamfer(sk, a, (10, 0), b, (0, 10), "distance_distance", 4.0, 6.0)
    assert _ends(sk, a)[1] == pytest.approx((4, 0))
    assert _ends(sk, b)[0] == pytest.approx((0, 6))
    assert _ends(sk, res.curve) == (pytest.approx((4, 0)), pytest.approx((0, 6)))
    values = sorted(d.param.value for d in sk.dimensions)
    assert values == [4.0, 6.0]
    out = solve(sk)
    assert out.solved and out.status is SketchStatus.UNDER and not out.redundant


def test_chamfer_angle_distance() -> None:
    sk, a, b = _l()
    res = chamfer(sk, a, (10, 0), b, (0, 10), "angle_distance", 5.0, angle=math.radians(30))
    end = _ends(sk, b)[0]
    assert end == pytest.approx((0, 5 * math.tan(math.radians(30))))
    angle = next(d for d in sk.dimensions if d.type == "angle")
    assert measure(sk, angle) == pytest.approx(math.radians(30))
    assert res.corner_point is not None
    assert solve(sk).solved


def _measured_u() -> tuple[Sketch, list[str]]:
    """A U of three lines, 39 down, 57 across and 31 up, each with its length."""
    sk = Sketch()
    pts = [(0, 39), (0, 0), (57, 0), (57, 31)]
    ids = [sk.add_line(*pts[i], *pts[i + 1]) for i in range(3)]
    lines = [sk.entities[i] for i in ids]
    for first, second in itertools.pairwise(lines):
        assert isinstance(first, Line) and isinstance(second, Line)
        sk.relate("coincident", first.p2, second.p1)
    for lid, kind in zip(ids, ("vertical", "horizontal", "vertical"), strict=True):
        sk.relate(kind, lid)
    for lid, size in zip(ids, (39, 57, 31), strict=True):
        sk.dimension("distance", [lid], Param(f"{size}", size))
    return sk, ids


def test_fillet_keeps_the_lengths_of_its_lines_up_to_the_corner() -> None:
    sk, (a, b, c) = _measured_u()
    names = [d.id for d in sk.dimensions]
    one = fillet(sk, a, (0, 20), b, (28, 0), 5.0)
    two = fillet(sk, b, (28, 0), c, (57, 15), 11.6)
    assert not one.report.dimensions and not two.report.dimensions
    kept = {d.id: d for d in sk.dimensions}
    assert [measure(sk, kept[n]) for n in names] == pytest.approx([39, 57, 31])
    assert kept[names[1]].entities == [one.corner_point, two.corner_point]
    out = solve(sk)
    assert out.solved and out.status is not SketchStatus.OVER and not out.redundant
    # The sizes still drive the shape.
    kept[names[1]].param = Param("61", 61)
    assert solve(sk).solved
    assert _ends(sk, b)[1][0] - _ends(sk, b)[0][0] == pytest.approx(61 - 5 - 11.6)


def test_chamfer_keeps_the_lengths_of_its_lines() -> None:
    sk, (a, b, _c) = _measured_u()
    res = chamfer(sk, a, (0, 20), b, (28, 0), "distance_distance", 4.0, 6.0)
    assert not res.report.dimensions
    out = solve(sk)
    assert out.solved and out.status is not SketchStatus.OVER and not out.redundant


def test_fillet_without_keep_still_drops_the_lengths() -> None:
    sk, (a, b, _c) = _measured_u()
    res = fillet(sk, a, (0, 20), b, (28, 0), 5.0, keep_corner=False, force=True)
    assert len(res.report.dimensions) == 2


def test_a_length_that_stops_short_of_the_corner_is_dropped() -> None:
    sk = Sketch()
    a = sk.add_line(5, 0, 20, 0)
    b = sk.add_line(0, 5, 0, 20)
    sk.dimension("distance", [a], Param("15", 15))
    res = fillet(sk, a, (10, 0), b, (0, 10), 2.0)
    assert len(res.report.dimensions) == 1 and res.corner_point is None


def test_rounding_a_corner_on_the_origin_does_not_over_define() -> None:
    """Both lines tied to the origin: the corner point needs that relation once."""
    sk = Sketch()
    o = sk.add_point(0, 0, construction=True)
    sk.relate("fixed", o)
    a, b = sk.add_line(0, 0, 40, 0), sk.add_line(0, 30, 0, 0)
    la, lb = sk.entities[a], sk.entities[b]
    assert isinstance(la, Line) and isinstance(lb, Line)
    sk.relate("coincident", la.p1, o)
    sk.relate("coincident", lb.p2, o)
    sk.relate("horizontal", a)
    sk.relate("vertical", b)
    result = fillet(sk, a, (20, 0), b, (0, 20), 5.0)
    solved = solve(sk)
    assert not solved.redundant and not solved.conflicting
    assert not result.report.relations


def test_the_join_a_fillet_replaces_is_not_reported_as_lost() -> None:
    sk = Sketch()
    a, b = sk.add_line(0, 0, 40, 0), sk.add_line(40, 0, 40, 30)
    la, lb = sk.entities[a], sk.entities[b]
    assert isinstance(la, Line) and isinstance(lb, Line)
    sk.relate("coincident", la.p2, lb.p1)
    assert not fillet(sk, a, (20, 0), b, (40, 20), 5.0).report.relations


@pytest.mark.parametrize("off", [0, 1])
def test_rounding_a_corner_keeps_the_relation_that_is_on(off: int) -> None:
    sk = Sketch()
    o = sk.add_point(0, 0, construction=True)
    sk.relate("fixed", o)
    a, b = sk.add_line(0, 0, 40, 0), sk.add_line(0, 30, 0, 0)
    la, lb = sk.entities[a], sk.entities[b]
    assert isinstance(la, Line) and isinstance(lb, Line)
    ties = [sk.relate("coincident", la.p1, o), sk.relate("coincident", lb.p2, o)]
    ties[off].off = True
    sk.relate("coincident", la.p1, lb.p2)
    sk.relate("horizontal", a)
    sk.relate("vertical", b)
    before = solve(sk).dof
    result = fillet(sk, a, (20, 0), b, (0, 20), 5.0)
    held = [r for r in sk.relations if r.type == "coincident" and o in r.entities]
    assert [r.off for r in held].count(False) == 1
    assert result.corner_point in next(r for r in held if not r.off).entities
    assert solve(sk).dof == before


def test_rounding_a_corner_keeps_the_users_own_relation() -> None:
    sk = Sketch()
    o = sk.add_point(0, 0, construction=True)
    sk.relate("fixed", o)
    a, b = sk.add_line(0, 0, 40, 0), sk.add_line(0, 30, 0, 0)
    la, lb = sk.entities[a], sk.entities[b]
    assert isinstance(la, Line) and isinstance(lb, Line)
    sk.relate("coincident", la.p1, o).weak = True  # added while drawing
    sk.relate("coincident", lb.p2, o)
    fillet(sk, a, (20, 0), b, (0, 20), 5.0)
    held = [r for r in sk.relations if r.type == "coincident" and o in r.entities]
    assert [r.weak for r in held] == [False]
