"""Outlines of sketch text as plain points, for drawing it in the sketch editor (D2951).

``outline_loops`` is kernel work: run it off the UI thread (CLAUDE.md rule 2).
"""

from __future__ import annotations

import dataclasses
from typing import Any

from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Line
from OCP.TopAbs import TopAbs_REVERSED, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Edge

from fdcad.core.sketch.model import Point, Sketch, entity_points
from fdcad.core.sketch.text import SketchText, layout

Vec = tuple[float, float]
#: Straight pieces for each glyph edge that is not a line.
CURVE_STEPS = 10


def followed(t: SketchText, sketch: Sketch) -> Sketch:
    """A small sketch with a copy of ``t`` and of the curve it follows only."""
    small = Sketch(texts=[dataclasses.replace(t, styles=[dict(run) for run in t.styles])])
    curve = sketch.entities.get(t.curve) if t.curve else None
    if curve is not None:
        points = [] if isinstance(curve, Point) else entity_points(curve)
        for eid in (curve.id, *points):
            small.entities[eid] = dataclasses.replace(sketch.entities[eid])
    return small


def outline_key(t: SketchText, sketch: Sketch) -> str:
    """Changes when the outlines of ``t`` do: with the text, or the curve it follows."""
    small = followed(t, sketch)
    return repr((small.texts, small.entities))


def outline_loops(sketch: Sketch, t: SketchText) -> list[list[Vec]]:
    """The closed outlines of ``t`` in sketch millimetres, the holes of its letters
    included. Raises TextError when it cannot be laid out. Kernel work."""
    loops: list[list[Vec]] = []
    for face in layout(t, sketch):
        wires = TopExp_Explorer(face, TopAbs_WIRE)
        while wires.More():
            loop: list[Vec] = []
            edges = BRepTools_WireExplorer(TopoDS.Wire(wires.Current()))
            while edges.More():
                loop += _edge_points(edges.Current())
                edges.Next()
            if len(loop) > 2:
                loops.append(loop)
            wires.Next()
    return loops


def _edge_points(edge: TopoDS_Edge) -> list[Vec]:
    """Points along ``edge`` in its own direction, without the last one."""
    curve: Any = BRepAdaptor_Curve(edge)
    t0, t1 = curve.FirstParameter(), curve.LastParameter()
    if edge.Orientation() == TopAbs_REVERSED:
        t0, t1 = t1, t0
    steps = 1 if curve.GetType() == GeomAbs_Line else CURVE_STEPS
    values = [curve.Value(t0 + (t1 - t0) * k / steps) for k in range(steps)]
    return [(p.X(), p.Y()) for p in values]
