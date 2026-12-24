"""Distances to part edges in the sketch editor (D3075, D3076)."""

from __future__ import annotations

import pytest

from fdcad.core.document.model import Feature, Param
from fdcad.core.sketch.links import LinkUpdate
from fdcad.core.sketch.model import Line
from fdcad.core.sketch.solver import mark_sides
from fdcad.ui.sketch_tools.edit import SketchEdit, new_sketch_data


def _edit() -> tuple[SketchEdit, str, str, str]:
    """A level line 1.6 mm inside the copy of an upright part edge."""
    edit = SketchEdit(
        Feature(
            "f7", "sketch", "Sketch 1", refs={"plane": {"feature": "f2"}}, data=new_sketch_data()
        )
    )
    sk = edit.sketch
    edge = sk.add_line(0, 42, 0, 0, construction=True)
    copied = sk.entities[edge]
    assert isinstance(copied, Line)
    copied.source = {"kind": "edge", "name": "edge(f6/cap/end|f6/side/e13)"}
    sk.relate("fixed", edge)
    level = sk.add_line(1.6, 10, 60, 10)
    sk.relate("horizontal", level)
    line = sk.entities[level]
    assert isinstance(line, Line)
    edit.checkpoint()
    edit.add_dimension("distance", [line.p1, edge], Param("1.6", 1.6))
    edit.refresh()
    return edit, edge, level, line.p1


def test_a_new_width_leaves_the_wall_inside() -> None:
    edit, _edge, level, start = _edit()
    width = edit.add_dimension("distance", [level], None)
    edit.refresh()
    edit.checkpoint()
    edit.set_dimension(width.id, Param("400", 400.0))
    assert edit.sketch.xy(start)[0] == pytest.approx(1.6)
    # The saved sketch keeps it too, when only a value changes and the part rebuilds.
    again = SketchEdit(edit.to_feature())
    again.checkpoint()
    again.set_dimension(width.id, Param("20", 20.0))
    assert again.sketch.xy(start)[0] == pytest.approx(1.6)


def test_opening_or_a_drag_that_moves_nothing_changes_nothing() -> None:
    """A sketch saved before the side was stored is left alone until it is changed."""
    feature = _edit()[0].to_feature()
    for dim in feature.data["dimensions"]:
        dim.pop("side")
    edit = SketchEdit(feature)
    edit.refresh()
    assert edit.to_feature().data["dimensions"] == feature.data["dimensions"]
    edit.checkpoint()  # a press and a move of a point that cannot follow
    edit.refresh()
    mark_sides(edit.sketch)
    assert edit.sketch.dimensions[0].side in (1, -1)  # a stored side alone is no change
    assert edit.drop_if_unchanged() and not edit.changed


def test_a_drag_across_the_edge_changes_the_side() -> None:
    edit, _edge, level, start = _edit()
    end = edit.sketch.entities[level]
    assert isinstance(end, Line)
    edit.drag_to({start: (-6.0, 10.0)})
    edit.refresh()
    assert edit.sketch.xy(start)[0] == pytest.approx(-1.6)
    edit.refresh()  # and it stays there
    assert edit.sketch.xy(start)[0] == pytest.approx(-1.6)


def test_update_copies_takes_the_line_with_the_edge() -> None:
    edit, edge, _level, start = _edit()
    assert edit.link_updates([LinkUpdate(edge, (30.0, 42.0, 30.0, 0.0))]) == 1
    assert edit.sketch.xy(start)[0] == pytest.approx(31.6)
    edit.undo()
    assert edit.sketch.xy(start)[0] == pytest.approx(1.6)
