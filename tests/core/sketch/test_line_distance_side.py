"""A distance to a line keeps its side through large changes (D3076)."""

from __future__ import annotations

import math

import pytest

from fdcad.core.document.model import Feature, Param, new_document
from fdcad.core.rebuild.engine import RebuildEngine
from fdcad.core.sketch import solver
from fdcad.core.sketch.links import LinkUpdate, apply_links
from fdcad.core.sketch.model import (
    Dimension,
    Line,
    Relation,
    Sketch,
    sketch_from_data,
    sketch_to_data,
)
from fdcad.core.sketch.solver import SketchStatus, mark_sides, solve


def _line(sketch: Sketch, eid: str) -> Line:
    line = sketch.entities[eid]
    assert isinstance(line, Line)
    return line


def _dim(sketch: Sketch, ids: list[str], value: float, dtype: str = "distance") -> Dimension:
    dim = Dimension(f"d{sketch.next_dimension}", dtype, ids, Param(f"{value}mm", value))
    sketch.next_dimension += 1
    sketch.dimensions.append(dim)
    return dim


def _box(sketch: Sketch, x0: float, y0: float, x1: float, y1: float, turn: float) -> list[str]:
    """Four lines round a rectangle, each running to the next, ``turn`` radians round."""
    c, s = math.cos(turn), math.sin(turn)
    p = [(x * c - y * s, x * s + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return [sketch.add_line(*p[i], *p[(i + 1) % 4]) for i in range(4)]


def _cavity(turn: float) -> tuple[Sketch, list[str], list[str]]:
    """A rectangle 1.6 mm inside two fixed edges of an 84 by 42 mm face."""
    sketch = Sketch()
    edges = _box(sketch, 0, 0, 84, 42, turn)
    sides = _box(sketch, 1.6, 1.6, 76, 35, turn)
    sketch.relations += [Relation("fixed", [e]) for e in edges]
    for a, b in zip(sides, [*sides[1:], sides[0]], strict=True):
        sketch.relations.append(Relation("coincident", [_line(sketch, a).p2, _line(sketch, b).p1]))
    if turn:
        sketch.relations += [Relation("perpendicular", sides[i : i + 2]) for i in range(3)]
        sketch.relations.append(Relation("parallel", [edges[0], sides[0]]))
    else:
        for i, line in enumerate(sides):
            sketch.relations.append(Relation(("horizontal", "vertical")[i % 2], [line]))
    _dim(sketch, [edges[3], sides[3]], 1.6)
    _dim(sketch, [edges[0], sides[0]], 1.6)
    assert solve(sketch).solved
    return sketch, edges, sides


def _corner(sketch: Sketch, line: str, turn: float) -> tuple[float, float]:
    x, y = sketch.xy(_line(sketch, line).p1)
    c, s = math.cos(turn), math.sin(turn)
    return x * c + y * s, y * c - x * s


@pytest.mark.parametrize("turn", [0.0, 0.3, 1.2])
@pytest.mark.parametrize("size", [(80.8, 38.8), (200.0, 90.0), (20.0, 8.0)])
def test_the_wall_stays_inside_the_edge(turn: float, size: tuple[float, float]) -> None:
    """The storage bin's cavity: its width put the 1.6 mm wall outside the part."""
    sketch, _edges, sides = _cavity(turn)
    for line, value in zip(sides, size, strict=False):
        mark_sides(sketch)
        _dim(sketch, [line], value)
        assert solve(sketch).solved
    result = solve(sketch)
    assert result.status is SketchStatus.FULL
    assert _corner(sketch, sides[0], turn) == pytest.approx((1.6, 1.6), abs=1e-5)
    assert _corner(sketch, sides[2], turn) == pytest.approx(
        (1.6 + size[0], 1.6 + size[1]), abs=1e-5
    )


def test_the_side_is_saved_and_older_sketches_solve_as_before() -> None:
    sketch, _edges, sides = _cavity(0.0)
    assert all(d.side is None for d in sketch.dimensions)
    assert "side" not in str(sketch_to_data(sketch)["dimensions"])
    old = sketch_from_data(sketch_to_data(sketch))
    _dim(old, [sides[0]], 80.8)
    solve(old)
    assert all(d.side is None for d in old.dimensions)  # solving stores nothing
    mark_sides(sketch)
    again = sketch_from_data(sketch_to_data(sketch))
    assert [d.side for d in again.dimensions] == [d.side for d in sketch.dimensions]
    assert all(d.side in (1, -1) for d in again.dimensions)
    # A rebuild with a new value starts from the saved places and keeps the side.
    _dim(again, [sides[0]], 300.0)
    assert solve(again).solved
    assert _corner(again, sides[0], 0.0) == pytest.approx((1.6, 1.6), abs=1e-6)


@pytest.mark.parametrize("dtype", ["distance", "doubled_distance"])
def test_a_point_keeps_its_side_of_an_axis(dtype: str) -> None:
    sketch = Sketch()
    axis = sketch.add_line(0, 0, 0, 10, construction=True)
    sketch.relate("fixed", axis)
    a, b = sketch.add_point(2, 5), sketch.add_point(30, 5)
    sketch.relate("horizontal", a, b)
    _dim(sketch, [a, axis], 4 if dtype == "doubled_distance" else 2, dtype)
    mark_sides(sketch)
    _dim(sketch, [a, b], 400)
    assert solve(sketch).solved
    assert sketch.xy(a)[0] == pytest.approx(2) and sketch.xy(b)[0] == pytest.approx(402)


def test_an_edge_that_moves_past_the_line_takes_it_along() -> None:
    """Update Copies: the far edge of a wider or narrower part, with its copy turned."""
    sketch = Sketch()
    edge = sketch.add_line(126, 0, 126, 42, construction=True)
    sketch.relate("fixed", edge)
    side = sketch.add_line(124.4, 5, 124.4, 30)
    sketch.relate("vertical", side)
    _dim(sketch, [edge, side], 1.6)
    mark_sides(sketch)
    apply_links(sketch, [LinkUpdate(edge, (84.0, 0.0, 84.0, 42.0))])
    assert solve(sketch).solved
    assert sketch.xy(_line(sketch, side).p1)[0] == pytest.approx(82.4)


def test_an_older_part_that_flips_gets_a_warning_and_the_same_geometry() -> None:
    """The side was not stored before: the result stays, but not without a word."""
    sketch, _edges, sides = _cavity(0.0)
    width = _dim(sketch, [sides[0]], 74.4)
    assert solve(sketch).solved
    width.param = Param("300", 300.0)
    doc = new_document()
    front = next(f.id for f in doc.features if f.name == "Front Plane")

    def built(sk: Sketch) -> tuple[list[str], float]:
        data = sketch_to_data(sk)
        doc.features[4:] = [
            Feature("f9", "sketch", "Cavity", refs={"plane": {"feature": front}}, data=data)
        ]
        result = RebuildEngine().rebuild(doc).results["f9"]
        assert result.sketch is not None
        codes = [i.code for i in result.issues if i.code == "distance_side"]
        return codes, _corner(result.sketch.model, sides[0], 0.0)[0]

    codes, x = built(sketch)
    assert codes == ["distance_side"] and x == pytest.approx(-1.6, abs=1e-5)
    mark_sides(sketch)
    codes, x = built(sketch)
    assert codes == [] and x == pytest.approx(1.6, abs=1e-5)


def test_a_side_along_an_axis_does_not_change_how_an_older_sketch_solves(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Older files store the side of level and upright distances (D770). The new search
    never runs for them, so their geometry cannot change."""

    def never(*_args: object) -> bool:
        raise AssertionError("the search ran for a sketch saved before")

    monkeypatch.setattr(solver, "_keep_sides", never)
    sketch, _edges, sides = _cavity(0.0)
    _dim(
        sketch, [_line(sketch, sides[0]).p1, _line(sketch, sides[0]).p2], 300, "horizontal_distance"
    )
    solve(sketch)
    assert sketch.dimensions[-1].side in (1, -1)
    solve(sketch)
    mark_sides(sketch)
    with pytest.raises(AssertionError, match="the search ran"):
        solve(sketch)
