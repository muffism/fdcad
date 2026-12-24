"""Relation tags keep clear of the shapes they belong to (DECISIONS D3021)."""

from __future__ import annotations

import time

import numpy as np
import pytest
from PySide6.QtCore import QPointF
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Param
from fdcad.core.sketch.model import Line, Sketch
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from fdcad.ui.sketch_tools.tag_layout import TagSpots
from tests.core.features.test_features import rect
from tests.ui.sketch_tools.p2_helpers import canvas_of


def _shown(canvas: SketchCanvas, sketch: Sketch, scale: float = 4.0) -> None:
    canvas.resize(800, 600)
    canvas.scale = scale
    canvas.center = (0.0, 0.0)
    canvas.grab()


def _small() -> Sketch:
    """A 6 by 4 mm rectangle: 24 by 16 pixels at the scale of a new sketch."""
    s = Sketch()
    rect(s, 10, 10, 16, 14)
    for e in [e for e in s.entities.values() if isinstance(e, Line)]:
        flat = abs(s.xy(e.p1)[1] - s.xy(e.p2)[1]) < 1e-9
        if not any(r.entities == [e.id] for r in s.relations):
            s.relate("horizontal" if flat else "vertical", e.id)
    return s


@pytest.mark.parametrize("turned", [False, True])
def test_no_tag_lies_on_a_small_shape(qtbot: QtBot, turned: bool) -> None:
    sketch = _small()
    canvas, _panel = canvas_of(qtbot, sketch)
    canvas.turned = turned
    _shown(canvas, sketch)
    assert canvas._tags  # there is room outside the shape
    for e in canvas.edit.sketch.entities.values():
        if not isinstance(e, Line):
            continue
        a, b = (canvas.to_screen(sketch.xy(p)) for p in (e.p1, e.p2))
        for k in range(21):
            at = a + (b - a) * (k / 20)
            assert canvas.tag_at(QPointF(at)) is None


def test_tags_do_not_lie_on_each_other_or_on_a_dimension(qtbot: QtBot) -> None:
    sketch = _small()
    line = next(e for e in sketch.entities.values() if isinstance(e, Line))
    sketch.dimension("distance", [line.id], Param("6", 6.0))
    canvas, _panel = canvas_of(qtbot, sketch)
    _shown(canvas, sketch)
    boxes = [r for r, _t, _i in canvas._tags] + list(canvas._labels.values())
    for i, one in enumerate(boxes):
        assert not any(one.intersects(two) for two in boxes[i + 1 :])


def test_a_tag_without_room_shows_when_zoomed_in_or_selected(qtbot: QtBot) -> None:
    sketch = _small()
    canvas, _panel = canvas_of(qtbot, sketch)
    _shown(canvas, sketch)
    few = {i for _r, _t, i in canvas._tags}
    every = {i for _a, _t, i in canvas._tag_entries()}
    assert few < every
    hidden = min(every - few)
    canvas.select_relations([hidden])
    canvas.grab()
    assert hidden in {i for _r, _t, i in canvas._tags}
    canvas.select_relations([])
    _shown(canvas, sketch, 20.0)
    assert {i for _r, _t, i in canvas._tags} == every


def test_panning_does_not_move_a_tag_against_its_shape(qtbot: QtBot) -> None:
    sketch = _small()
    canvas, _panel = canvas_of(qtbot, sketch)
    _shown(canvas, sketch)

    def places() -> list[tuple[float, float]]:
        zero = canvas.to_screen((0.0, 0.0))
        return [(r.x() - zero.x(), r.y() - zero.y()) for r, _t, _i in canvas._tags]

    before = places()
    canvas.center = (3.37, -1.21)
    canvas.grab()
    assert np.allclose(before, places())


def test_the_usual_place_stays_when_it_is_free() -> None:
    spots = TagSpots(400, 300, (200.0, 150.0))
    spots.add_segments(np.array([[0.0, 150.0]]), np.array([[400.0, 150.0]]))
    assert spots.place(200.0, 150.0, 15.0, 14.0, 0) == (206.0, 154.0)
    assert spots.place(200.0, 150.0, 15.0, 14.0, 1) == (179.0, 154.0)  # the first is taken


def test_a_line_far_past_the_view_is_followed_inside_it_only() -> None:
    spots = TagSpots(400, 300, (200.0, 150.0))
    spots.add_segments(np.array([[-1e7, 100.0]]), np.array([[1e7, 100.0]]))
    assert spots.place(200.0, 92.0, 15.0, 14.0, 0) == (206.0, 74.0)  # above the line


def test_a_large_sketch_is_laid_out_quickly(qtbot: QtBot) -> None:
    sketch = Sketch()
    for i in range(40):
        for j in range(25):
            lid = sketch.add_line(i * 5, j * 5, i * 5 + 4, j * 5)
            sketch.relate("horizontal", lid)
    canvas, _panel = canvas_of(qtbot, sketch)
    _shown(canvas, sketch)
    best = 1.0
    for _ in range(5):
        t0 = time.perf_counter()
        spots = canvas._tag_spots()
        for anchor, _t, _i in canvas._tag_entries():
            p = canvas.to_screen(anchor)
            spots.place(p.x(), p.y(), 15.0, 14.0, 0)
        best = min(best, time.perf_counter() - t0)
    assert best < 0.1
