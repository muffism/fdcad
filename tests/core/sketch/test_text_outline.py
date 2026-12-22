"""Outlines of sketch text for drawing it in the editor (D2951)."""

from __future__ import annotations

import math

import pytest

from fdcad.core.sketch.model import Sketch
from fdcad.core.sketch.text import SketchText, TextError, layout
from fdcad.core.sketch.text_outline import followed, outline_key, outline_loops


def _area(loop: list[tuple[float, float]]) -> float:
    pairs = zip(loop, [*loop[1:], loop[0]], strict=True)
    return abs(sum(ax * by - bx * ay for (ax, ay), (bx, by) in pairs)) / 2


def test_loops_follow_the_letters_with_their_holes() -> None:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    t = SketchText("t1", "LO", height=10.0)
    s = Sketch(texts=[t])
    loops = outline_loops(s, t)
    assert len(loops) == 3  # L, and O with its hole
    faces = 0.0
    for face in layout(t, s):
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props)
        faces += abs(props.Mass())
    left, *rest = sorted(loops, key=lambda loop: min(x for x, _y in loop))
    rest.sort(key=_area)
    assert _area(left) + _area(rest[1]) - _area(rest[0]) == pytest.approx(faces, rel=0.01)


def test_the_key_follows_the_text_and_its_curve() -> None:
    s = Sketch()
    line = s.add_line(0, 0, 40, 0)
    other = s.add_line(0, 30, 40, 30)
    t = SketchText("t1", "AB", curve=line)
    s.texts = [t]
    key = outline_key(t, s)
    s.entities[s.entities[other].p2].x = 55.0  # type: ignore[union-attr]
    assert outline_key(t, s) == key  # another curve does not matter
    s.entities[s.entities[line].p2].y = 40.0  # type: ignore[union-attr]
    moved = outline_key(t, s)
    assert moved != key
    t.height = 7.0
    assert outline_key(t, s) != moved
    small = followed(t, s)
    assert set(small.entities) == {line, s.entities[line].p1, s.entities[line].p2}  # type: ignore[union-attr]
    ys = [y for loop in outline_loops(small, small.texts[0]) for _x, y in loop]
    assert max(ys) > 7.0 * math.sin(math.radians(45))  # it runs up the turned line


def test_text_that_cannot_be_laid_out_says_why() -> None:
    t = SketchText("t1", "A", curve="gone")
    with pytest.raises(TextError, match="was deleted"):
        outline_loops(Sketch(texts=[t]), t)
