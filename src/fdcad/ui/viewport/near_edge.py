"""An edge next to the face under the cursor is picked before that face (D2967).

The kernel sorts what lies near the cursor by its distance from the eye, and only then
by kind. The edge of an outer corner is nearer than the faces beside it, so it wins from
six pixels away. The edge of an inner corner, and the rim of a hole, lies behind the
face in front of it, so it won only on the very pixel it is drawn on, or never. Here the
face still decides what is in front: only an edge or a corner of that same face, near
the cursor, is taken before it, so nothing hidden is picked.
"""

from __future__ import annotations

from typing import Any


def border(context: Any, part: Any) -> Any | None:
    """The corner, or else the edge, near the cursor that belongs to the detected face of
    ``part``. None when another kind of item is detected or nothing is near."""
    from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as ShapeMap
    from OCP.StdSelect import StdSelect_BRepOwner
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX
    from OCP.TopExp import TopExp

    if part is None or not context.HasDetected():
        return None
    owner = context.DetectedOwner()
    if not isinstance(owner, StdSelect_BRepOwner) or not owner.IsSameSelectable(part):
        return None
    if owner.Shape().ShapeType() != TopAbs_FACE:
        return None
    edge, own = None, None
    context.InitDetected()
    while context.MoreDetected():
        near = context.DetectedCurrentOwner()
        context.NextDetected()
        if not isinstance(near, StdSelect_BRepOwner) or not near.IsSameSelectable(part):
            continue
        kind = near.Shape().ShapeType()
        if kind not in (TopAbs_EDGE, TopAbs_VERTEX) or (kind == TopAbs_EDGE and edge is not None):
            continue
        if own is None:
            own = ShapeMap()
            TopExp.MapShapes_s(owner.Shape(), own)
        if own.Contains(near.Shape()):
            if kind == TopAbs_VERTEX:
                return near.Shape()
            edge = near.Shape()
    return edge


def prefer(context: Any, part: Any, view: Any) -> bool:
    """Make the kernel detect, highlight and pick the ``border`` item. True when one was
    taken in place of the face."""
    wanted = border(context, part)
    if wanted is None:
        return False
    for _ in range(context.MainSelector().NbPicked() + 1):
        context.HilightNextDetected(view, False)
        owner = context.DetectedOwner()
        if owner is not None and hasattr(owner, "Shape") and owner.Shape().IsSame(wanted):
            return True
    return False
