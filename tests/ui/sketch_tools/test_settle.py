"""A changed size leaves the free arcs of a sketch as they were drawn (D3024)."""

from __future__ import annotations

import itertools
import math
import time

import pytest

from fdcad.core.document.model import Feature, Param
from fdcad.core.sketch.model import Arc, Line, Sketch, sketch_from_data, sketch_to_data
from fdcad.core.sketch.settle import settle
from fdcad.core.sketch.solver import solve
from fdcad.ui.sketch_tools.edit import SketchEdit
from fdcad.ui.sketch_tools.shape_tools import SlotTool
from tests.ui.sketch_tools.p2_helpers import edit_of, free

W = 2.0


def _slots(count: int = 1) -> tuple[SketchEdit, str, list[Line]]:
    """Slots 15 long and 2 W wide beside a fixed point at 0, 0, and their middle lines."""
    sk = Sketch()
    zero = sk.add_point(0.0, 0.0, construction=True)
    sk.relate("fixed", zero)
    edit = edit_of(sk)
    for i in range(count):
        tool = SlotTool(edit)
        for x, y in ((5.0, 5.0), (20.0, 5.0), (20.0, 5.0 + W)):
            tool.click(free(x + 30.0 * i, y))
    middles = [e for e in edit.sketch.curves(True) if isinstance(e, Line) and e.construction]
    assert len(middles) == count
    return edit, zero, middles


def _shape(edit: SketchEdit) -> list[float]:
    sk = edit.sketch
    return [round(sk.radius(e.id), 6) for e in sk.curves(True) if isinstance(e, Arc)]


def _add(edit: SketchEdit, dtype: str, ids: list[str], value: float) -> None:
    edit.sketch.dimension(dtype, ids, Param(str(value), value))
    edit.refresh()
    assert edit.result is not None and edit.result.solved


@pytest.mark.parametrize("value", [8.0, 15.0, 30.0, 60.0, 100.0, 400.0])
@pytest.mark.parametrize("what", ["line", "across", "up", "length"])
def test_a_dimension_does_not_change_the_width_of_a_slot(what: str, value: float) -> None:
    edit, zero, (middle,) = _slots()
    dtype, ids = {
        "line": ("distance", [middle.id, zero]),
        "across": ("horizontal_distance", [middle.p1, zero]),
        "up": ("vertical_distance", [middle.p1, zero]),
        "length": ("distance", [middle.id]),
    }[what]
    _add(edit, dtype, ids, value)
    assert _shape(edit) == [W, W]


def test_a_slot_moved_past_its_own_end_moves_as_a_whole() -> None:
    edit, zero, (middle,) = _slots()
    _add(edit, "horizontal_distance", [middle.p1, zero], 60.0)
    sk = edit.sketch
    assert sk.xy(middle.p2)[0] - sk.xy(middle.p1)[0] == pytest.approx(15.0)


@pytest.mark.parametrize("at", [(0.0, 0.0), (60.0, 5.0), (100.0, 50.0), (10.0, -30.0)])
def test_a_relation_does_not_change_the_width_of_a_slot(at: tuple[float, float]) -> None:
    edit, _zero, (middle,) = _slots()
    sk = edit.sketch
    there = sk.add_point(*at)
    sk.relate("fixed", there)
    sk.relate("coincident", middle.p1, there)
    edit.refresh()
    assert edit.result is not None and edit.result.solved
    assert sk.xy(middle.p1) == pytest.approx(at)
    assert _shape(edit) == [W, W]


def test_a_turned_slot_keeps_its_width() -> None:
    edit, _zero, (middle,) = _slots()
    sk = edit.sketch
    sk.relations = [r for r in sk.relations if r.type != "horizontal"]
    base = sk.add_line(0.0, 0.0, 10.0, 0.0, construction=True)
    sk.relate("fixed", base)
    _add(edit, "angle", [base, middle.id], math.radians(60.0))
    assert _shape(edit) == [W, W]


def test_a_changed_width_changes_only_its_own_slot() -> None:
    edit, _zero, middles = _slots(3)
    sk = edit.sketch
    for a, b in itertools.pairwise(middles):
        _add(edit, "horizontal_distance", [a.p1, b.p1], 30.0)
    arcs = [e.id for e in sk.curves(True) if isinstance(e, Arc)]
    _add(edit, "radius", [arcs[0]], 3.5)
    assert _shape(edit) == [3.5, 3.5, W, W, W, W]


def test_nothing_moves_when_the_sketch_fits_or_cannot_fit() -> None:
    edit, zero, (middle,) = _slots()
    assert not settle(edit.sketch)
    _add(edit, "horizontal_distance", [middle.p1, zero], 9.0)
    edit.sketch.dimension("horizontal_distance", [middle.p1, zero], Param("12", 12.0))
    before = {e: edit.sketch.xy(e) for e in (middle.p1, middle.p2)}
    assert not settle(edit.sketch)
    assert {e: edit.sketch.xy(e) for e in before} == before


def test_many_joined_slots_do_not_take_long() -> None:
    """Looking for the radii to let go took 22 s here."""
    edit, _zero, middles = _slots(24)
    sk = edit.sketch
    for a, b in itertools.pairwise(middles):
        sk.dimension("horizontal_distance", [a.p1, b.p1], Param("30", 30.0))
    lines = [e.id for e in sk.curves(True) if isinstance(e, Line) and not e.construction]
    sk.dimension("distance", lines[:2], Param("5", 5.0))
    start = time.perf_counter()
    settle(sk)
    assert time.perf_counter() - start < 2.0


DIMENSIONS = ["line", "across", "up", "length", "radius", "angle"]


def _outdated(what: str, value: float) -> tuple[Feature, str]:
    """A slot sketch in which a variable gave a dimension a new value after it was
    stored, and the end of the slot."""
    edit, zero, (middle,) = _slots()
    sk = edit.sketch
    arc = next(e.id for e in sk.curves(True) if isinstance(e, Arc))
    if what == "angle":
        sk.relations = [r for r in sk.relations if r.type != "horizontal"]
        base = sk.add_line(0.0, 0.0, 10.0, 0.0, construction=True)
        sk.relate("fixed", base)
        value = math.radians(value)
    dtype, ids = {
        "line": ("distance", [middle.id, zero]),
        "across": ("horizontal_distance", [middle.p1, zero]),
        "up": ("vertical_distance", [middle.p1, zero]),
        "length": ("distance", [middle.id]),
        "radius": ("radius", [arc]),
        "angle": ("angle", [base if what == "angle" else "", middle.id]),
    }[what]
    sk.dimension(dtype, ids, Param("=size", value))
    return edit.to_feature(), middle.p1


@pytest.mark.parametrize("value", [8.0, 30.0, 60.0, 100.0])
@pytest.mark.parametrize("what", DIMENSIONS)
def test_an_opened_sketch_shows_what_the_part_has(what: str, value: float) -> None:
    feature, end = _outdated(what, value)
    part = sketch_from_data(feature.data)
    solve(part)
    edit = SketchEdit(feature)
    opened = sketch_to_data(edit.sketch)
    assert opened == sketch_to_data(part)
    edit.refresh()
    assert sketch_to_data(edit.sketch) == opened  # also when nothing solves it
    edit.checkpoint()
    edit.sketch.relate("fixed", edit.sketch.add_point(1.0, 1.0))
    edit.sketch.point(end).construction = True
    edit.refresh()
    edit.undo()
    assert sketch_to_data(edit.sketch) == opened
    edit.redo()
    edit.rollback(0)
    assert sketch_to_data(edit.sketch) == opened
