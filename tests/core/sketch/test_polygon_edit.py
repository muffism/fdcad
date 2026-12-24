"""Edit a polygon after it is drawn (TR114 item 2, D1709)."""

from __future__ import annotations

import itertools
import math

import pytest

from fdcad.core.document.model import Feature, Param, new_document
from fdcad.core.rebuild.engine import RebuildEngine
from fdcad.core.sketch.model import Circle, Line, Sketch, sketch_to_data
from fdcad.core.sketch.ops.shapes import ShapeError, polygon
from fdcad.core.sketch.polygon_edit import edit_polygon, find_polygon, uneven_polygons
from fdcad.core.sketch.solver import SketchStatus, solve
from fdcad.samples.parts import SAMPLES


def _hexagon(sk: Sketch, inscribed: bool = True) -> tuple[list[str], str]:
    made = polygon(sk, (5.0, 5.0), (15.0, 5.0), 6, inscribed)
    return made.curves, made.construction[0]


@pytest.mark.parametrize("inscribed", [True, False])
def test_a_drawn_polygon_is_found_again(inscribed: bool) -> None:
    sk = Sketch()
    lines, circle = _hexagon(sk, inscribed)
    info = find_polygon(sk, lines[2])
    assert info is not None
    assert info.sides == 6 and info.inscribed is inscribed and info.circle == circle
    assert info.radius == pytest.approx(10.0)
    assert info.angle == pytest.approx(0.0, abs=1e-9)
    assert find_polygon(sk, sk.add_line(0, 0, 1, 1)) is None


def test_edit_to_a_triangle_keeps_the_centre_and_circle_dimension() -> None:
    sk = Sketch()
    lines, circle = _hexagon(sk)
    c = sk.entities[circle]
    assert isinstance(c, Circle)
    centre = c.center
    dim = sk.dimension("diameter", [circle], Param("20mm", 20.0))
    sk.relate("fixed", centre)
    info = find_polygon(sk, lines[0])
    assert info is not None
    new = edit_polygon(sk, info, 3, False, 6.0, math.pi / 2)
    assert len(new) == 3
    assert all(lid not in sk.entities for lid in lines)
    assert isinstance(sk.entities[circle], Circle)
    assert sk.entities[circle].center == centre  # type: ignore[union-attr]
    assert dim.param.value == pytest.approx(12.0)
    assert solve(sk).solved
    again = find_polygon(sk, new[0])
    assert again is not None and again.sides == 3 and not again.inscribed
    assert again.radius == pytest.approx(6.0)
    assert again.angle == pytest.approx(math.pi / 2)
    assert sum(isinstance(e, Line) for e in sk.entities.values()) == 3


def test_bad_values_change_nothing() -> None:
    sk = Sketch()
    lines, _circle = _hexagon(sk)
    info = find_polygon(sk, lines[0])
    assert info is not None
    with pytest.raises(ShapeError):
        edit_polygon(sk, info, 2, True, 5.0, 0.0)
    assert all(lid in sk.entities for lid in lines)


def _turns(sk: Sketch, lines: list[str]) -> list[float]:
    """The turn from each side to the next, in degrees."""
    way = []
    for lid in lines:
        ln = sk.entities[lid]
        assert isinstance(ln, Line)
        (x1, y1), (x2, y2) = sk.xy(ln.p1), sk.xy(ln.p2)
        way.append(math.degrees(math.atan2(y2 - y1, x2 - x1)))
    return [(b - a) % 360 for a, b in itertools.pairwise([*way, way[0]])]


@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("sides", [3, 4, 6, 7, 8, 12])
def test_sides_that_touch_stay_regular_at_a_new_size(sides: int, flat: bool) -> None:
    """D3073: an even number of sides came out with wide and narrow corners in turn."""
    for size in (6.0, 10.0, 40.0):
        sk = Sketch()
        made = polygon(sk, (0.0, 0.0), (0.0, 6.0), sides, inscribed=False)
        assert made.centre is not None
        sk.relate("fixed", made.centre)
        if flat:
            sk.relate("horizontal", made.curves[0])
        sk.dimension("diameter", [made.construction[0]], Param(f"{size:g}", size))
        out = solve(sk)
        assert out.solved and out.dof == (0 if flat else 1)
        assert out.status is (SketchStatus.FULL if flat else SketchStatus.UNDER)
        assert _turns(sk, made.curves) == pytest.approx([360 / sides] * sides, abs=1e-3)


def _old_hexagon(size: float) -> tuple[Sketch, list[str]]:
    """A hexagon as saved before D3073: Tangent on every side, no second circle."""
    sk = Sketch()
    made = polygon(sk, (0.0, 0.0), (0.0, 6.0), 6, inscribed=False)
    circle, outer = made.construction
    sk.entities.pop(outer)
    sk.relations = [r for r in sk.relations if outer not in r.entities and r.type != "tangent"]
    for lid in made.curves:
        sk.relate("tangent", lid, circle)
    assert made.centre is not None
    sk.relate("fixed", made.centre)
    sk.dimension("diameter", [circle], Param("=Flats", size))
    return sk, made.curves


def test_an_old_uneven_polygon_is_found_and_editing_makes_it_regular() -> None:
    sk, lines = _old_hexagon(12.0)
    assert solve(sk).solved and not uneven_polygons(sk)  # never resized: still regular
    sk, lines = _old_hexagon(20.0)
    solve(sk)
    (info,) = uneven_polygons(sk)
    assert set(info.lines) == set(lines) and not info.inscribed
    new = edit_polygon(sk, info, 6, False, info.radius, info.angle)
    assert sk.dimensions[0].param.expr == "=Flats"  # the size did not change
    assert solve(sk).solved and not uneven_polygons(sk)
    assert _turns(sk, new) == pytest.approx([60.0] * 6, abs=1e-3)
    again = find_polygon(sk, new[0])
    assert again is not None and again.outer is not None and again.sides == 6
    third = edit_polygon(sk, again, 5, True, 9.0, 0.0)  # the second circle goes too
    assert sum(isinstance(e, Circle) for e in sk.entities.values()) == 1
    assert solve(sk).solved and find_polygon(sk, third[0]) is not None


def test_a_part_with_an_uneven_polygon_gets_a_warning() -> None:
    doc = new_document()
    sk, _lines = _old_hexagon(20.0)
    sk.dimensions[0].param = Param("20", 20.0)
    front = next(f.id for f in doc.features if f.name == "Front Plane")
    doc.features.append(
        Feature(
            "f9", "sketch", "Old Hex", refs={"plane": {"feature": front}}, data=sketch_to_data(sk)
        )
    )
    (issue,) = RebuildEngine().rebuild(doc).results["f9"].issues
    assert issue.code == "uneven_polygon" and "Edit Polygon" in issue.message


def test_the_hex_samples_take_another_size() -> None:
    doc = SAMPLES["hex_fasteners"]()
    flats = next(v for v in doc.variables if v.name == "Flats")
    flats.expr, flats.value = "13mm", 13.0
    report = RebuildEngine().rebuild(doc)
    heads = [r.sketch.model for r in report.results.values() if r.sketch is not None]
    found = 0
    for model in heads:
        line = next((e.id for e in model.curves() if isinstance(e, Line)), None)
        info = find_polygon(model, line) if line is not None else None
        if info is not None:
            found += 1
            assert info.radius == pytest.approx(6.5)
            assert _turns(model, list(info.lines)) == pytest.approx([60.0] * 6, abs=1e-3)
    assert found == 2
