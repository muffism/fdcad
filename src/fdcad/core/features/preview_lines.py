"""Cross lines of a Fillet or Chamfer face for the Full preview (PV3 item 2, D1032).

Each face gets lines that join its two long edges: arcs for a round, straight lines
for a chamfer. They are iso curves of the face's surface across its short direction,
at evenly spaced parameters along its length, cut where the face ends (D2931).
No Qt; runs off the UI thread.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.BRepTools import BRepTools
from OCP.GCPnts import GCPnts_AbscissaPoint
from OCP.GeomAdaptor import GeomAdaptor_Curve
from OCP.gp import gp_Pnt2d
from OCP.IntTools import IntTools_FClass2d
from OCP.TopAbs import TopAbs_OUT
from OCP.TopoDS import TopoDS, TopoDS_Edge, TopoDS_Face, TopoDS_Shape

#: Spacing of the lines along a face, in millimetres, and the count bounds per face.
LINE_SPACING_MM = 3.0
MIN_LINES = 3
MAX_LINES = 40

#: Places checked along a line, and halvings that find where it leaves the face.
SAMPLES = 16
HALVINGS = 10
#: How far the two end lines sit inside the face, as a part of its length: exactly on
#: the edge, a rounding error would count them as outside.
INSET = 1e-4

#: Feature types whose Full preview draws cross lines.
LINE_FEATURES = frozenset({"fillet", "chamfer"})


def line_count(length: float) -> int:
    """Lines for a face ``length`` mm long, both end lines included."""
    return max(MIN_LINES, min(MAX_LINES, round(length / LINE_SPACING_MM) + 1))


def _length(curve: object, first: float, last: float) -> float:
    return float(GCPnts_AbscissaPoint.Length_s(GeomAdaptor_Curve(curve, first, last)))


def _parts_inside(
    inside: Callable[[float], bool], lo: float, hi: float
) -> list[tuple[float, float]]:
    """The stretches of ``lo`` to ``hi`` that are inside the face."""

    def border(out: float, within: float) -> float:
        for _ in range(HALVINGS):
            mid = (out + within) / 2
            out, within = (out, mid) if inside(mid) else (mid, within)
        return within

    if inside(lo) and inside((lo + hi) / 2) and inside(hi):
        return [(lo, hi)]  # nearly every line: no need to look closer
    step = (hi - lo) / SAMPLES
    at = [lo + step * (i + 0.5) for i in range(SAMPLES)]
    hits = [inside(t) for t in at]
    parts: list[tuple[float, float]] = []
    start = 0.0
    for i, hit in enumerate(hits):
        if hit and (i == 0 or not hits[i - 1]):
            edge = lo if i == 0 else at[i - 1]
            start = edge if inside(edge) else border(edge, at[i])
        if hit and (i == SAMPLES - 1 or not hits[i + 1]):
            edge = hi if i == SAMPLES - 1 else at[i + 1]
            parts.append((start, edge if inside(edge) else border(edge, at[i])))
    return parts


def cross_lines(face: TopoDS_Face) -> list[TopoDS_Edge]:
    """The cross lines of one round or chamfer face; empty if it cannot be made."""
    surface = BRep_Tool.Surface_s(face)
    if surface is None:
        return []
    u0, u1, v0, v1 = BRepTools.UVBounds_s(face)
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    along_v = _length(surface.UIso(um), v0, v1)  # a curve running in v at mid u
    along_u = _length(surface.VIso(vm), u0, u1)
    if along_v >= along_u:  # v runs along the edges: cross lines are curves in u
        length, lo, hi, across = along_v, v0, v1, (u0, u1)
        iso = surface.VIso
    else:
        length, lo, hi, across = along_u, u0, u1, (v0, v1)
        iso = surface.UIso
    # The surface can go on past the face: a corner is a triangle on a larger patch.
    classifier = IntTools_FClass2d(face, 1e-6)
    v_along = along_v >= along_u
    count = line_count(length)
    lo, hi = lo + (hi - lo) * INSET, hi - (hi - lo) * INSET
    edges: list[TopoDS_Edge] = []
    for i in range(count):
        t = lo + (hi - lo) * i / (count - 1)

        def inside(s: float, t: float = t) -> bool:
            point = gp_Pnt2d(s, t) if v_along else gp_Pnt2d(t, s)
            return bool(classifier.Perform(point) != TopAbs_OUT)

        for first, last in _parts_inside(inside, *across):
            maker = BRepBuilderAPI_MakeEdge(iso(t), first, last)
            if maker.IsDone():
                edges.append(maker.Edge())
    return edges


def lines_of(faces: Sequence[TopoDS_Shape]) -> list[TopoDS_Edge]:
    """Cross lines of every face in ``faces``."""
    out: list[TopoDS_Edge] = []
    for face in faces:
        try:
            out.extend(cross_lines(TopoDS.Face(face)))
        except Exception:  # a face without a usable surface just has no lines
            continue
    return out
