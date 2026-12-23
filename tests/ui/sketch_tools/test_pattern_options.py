"""Sketch pattern options: model edge direction, radius and angle (TR107, D1308)."""

from __future__ import annotations

import math

import pytest

from fdcad.core.document.model import Param
from fdcad.core.sketch.model import Circle, Line
from fdcad.core.sketch.solver import SketchStatus
from fdcad.ui.sketch_tools.pattern_tools import CircularPatternTool, LinearPatternTool
from tests.ui.sketch_tools.p2_helpers import edit_of


def test_a_model_edge_sets_direction_1_and_is_held_by_a_fixed_copy() -> None:
    edit = edit_of()
    seed = edit.sketch.add_circle(0.0, 0.0, 1.0)
    tool = LinearPatternTool(edit)
    tool.tolerance = 0.5
    tool.model_lines = [[(0.0, -10.0), (10.0, 0.0)]]  # a 45 degree part edge
    tool.picks = [seed]
    tool.option_changed("pick_direction1")
    assert tool.pick_for == "direction1"
    from fdcad.ui.sketch_tools.inference import Snap

    tool.click(Snap("free", 5.0, -5.0))
    assert tool.angle1 == pytest.approx(math.pi / 4)
    assert tool.direction_model is not None
    assert tool.option_changed("make")
    copy = edit.sketch.entities[tool.direction_line or ""]
    assert isinstance(copy, Line) and copy.construction
    ends = sorted([edit.sketch.xy(copy.p1), edit.sketch.xy(copy.p2)])
    assert ends == [pytest.approx((0.0, -10.0)), pytest.approx((10.0, 0.0))]


def test_circular_radius_and_angle_move_the_centre() -> None:
    edit = edit_of()
    seed = edit.sketch.add_circle(10.0, 0.0, 1.0)
    tool = CircularPatternTool(edit)
    tool.picks = [seed]
    tool._sync_polar()
    assert tool.radius == pytest.approx(10.0) and tool.start_angle == pytest.approx(0.0)
    tool.radius = 4.0
    tool.start_angle = math.pi / 2
    tool.option_changed("radius")
    assert (tool.cx, tool.cy) == pytest.approx((10.0, -4.0))
    assert tool.centre_point is None
    tool.radius = 0.0
    tool.option_changed("radius")
    assert "greater than zero" in tool.message
    assert tool.radius == pytest.approx(4.0)


def test_a_pattern_on_a_dimensioned_circle_is_not_over_defined() -> None:
    """Holes on a bolt circle: the pattern's own radius dimension only measures."""
    edit = edit_of()
    sk = edit.sketch
    centre = sk.add_point(0.0, 0.0, construction=True)
    sk.relate("fixed", centre)
    ring, seed = sk.add_circle(0.0, 0.0, 22.0), sk.add_circle(0.0, 22.0, 5.0)
    ring_circle, hole = sk.entities[ring], sk.entities[seed]
    assert isinstance(ring_circle, Circle) and isinstance(hole, Circle)
    sk.relate("coincident", ring_circle.center, centre)
    sk.relate("coincident", hole.center, ring)
    sk.dimension("radius", [ring], Param("22", 22.0))
    sk.dimension("radius", [seed], Param("5", 5.0))
    tool = CircularPatternTool(edit)
    tool.picks = [seed]
    tool.count, tool.centre_point = 8, centre
    assert tool.option_changed("make")
    edit.refresh()
    assert edit.result is not None and edit.result.status is not SketchStatus.OVER
    reference = [d for d in sk.dimensions if not d.driving]
    assert [d.type for d in reference] == ["distance"]
    assert "already gives 1 of its sizes" in tool.message
