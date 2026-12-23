"""An edge next to the face under the cursor is picked before that face (D2967).

The kernel sorts what lies near the cursor by its distance from the eye, and only then
by kind. The edge of an outer corner is nearer than the faces beside it, so it wins from
six pixels away. The edge of an inner corner, and the rim of a hole, lies behind the
face in front of it, so it won only on the very pixel it is drawn on, or never. Here the
face still decides what is in front: only an edge or a corner of that same face, near
the cursor and in sight there, is taken before it. The far rim and the seam of a round
wall are edges of that wall too, hidden behind it, so sight is checked along a ray.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

#: A face this many pixels in front of an edge, or less, does not hide it. The faces that
#: meet at the edge are drawn as flat pieces, so they can lie a little in front of it.
_SLACK_PX = 2.0


def border(context: Any, part: Any) -> list[Any]:
    """The corners, then the edges, near the cursor that belong to the detected face of
    ``part``, nearest first. Empty when another kind of item is detected."""
    from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as ShapeMap
    from OCP.StdSelect import StdSelect_BRepOwner
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX
    from OCP.TopExp import TopExp

    if part is None or not context.HasDetected():
        return []
    owner = context.DetectedOwner()
    if not isinstance(owner, StdSelect_BRepOwner) or not owner.IsSameSelectable(part):
        return []
    if owner.Shape().ShapeType() != TopAbs_FACE:
        return []
    found: dict[Any, list[Any]] = {TopAbs_VERTEX: [], TopAbs_EDGE: []}
    own = None
    context.InitDetected()
    while context.MoreDetected():
        near = context.DetectedCurrentOwner()
        context.NextDetected()
        if not isinstance(near, StdSelect_BRepOwner) or not near.IsSameSelectable(part):
            continue
        kind = near.Shape().ShapeType()
        if kind not in found:
            continue
        if own is None:
            own = ShapeMap()
            TopExp.MapShapes_s(owner.Shape(), own)
        if own.Contains(near.Shape()):
            found[kind].append(near.Shape())
    return [*found[TopAbs_VERTEX], *found[TopAbs_EDGE]]


def picked_points(selector: Any, shapes: list[Any]) -> list[Any]:
    """The point of each shape that the selector found near the cursor, or None."""
    points: list[Any] = [None] * len(shapes)
    for rank in range(1, selector.NbPicked() + 1):
        owner = selector.Picked(rank)
        if owner is None or not hasattr(owner, "Shape"):
            continue
        for i, shape in enumerate(shapes):
            if points[i] is None and owner.Shape().IsSame(shape):
                points[i] = selector.PickedPoint(rank)
    return points


def in_sight(selector: Any, part: Any, view: Any, point: Any, slack: float | None = None) -> bool:
    """True when no face of ``part`` lies between ``point`` and the eye of ``view``, by more
    than ``slack`` mm. The selector forgets its last picks."""
    from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Vec
    from OCP.StdSelect import StdSelect_BRepOwner
    from OCP.TopAbs import TopAbs_FACE

    camera = view.Camera()
    eye = camera.Eye()
    if camera.IsOrthographic():
        # Every sight line is parallel: begin well outside the part.
        box = part.BoundingBox()
        away = 2.0 * math.sqrt(box.SquareExtent()) + 1.0 if not box.IsVoid() else 1.0
        eye = gp_Pnt(point.XYZ())
        eye.Translate(gp_Vec(camera.Direction()).Multiplied(-away))
    if eye.Distance(point) < 1e-9:
        return True
    if slack is None:
        slack = _SLACK_PX * view.Convert(1)
    sight = gp_Dir(gp_Vec(eye, point))
    selector.Pick(gp_Ax1(eye, sight), view)
    for rank in range(1, selector.NbPicked() + 1):
        owner = selector.Picked(rank)
        if not isinstance(owner, StdSelect_BRepOwner) or not owner.IsSameSelectable(part):
            continue
        if owner.Shape().ShapeType() != TopAbs_FACE:
            continue
        # One hit for each face: the nearest to the eye.
        if gp_Vec(selector.PickedPoint(rank), point).Dot(gp_Vec(sight)) > slack:
            return False
    return True


def prefer(context: Any, part: Any, view: Any, again: Callable[[], Any]) -> bool:
    """Make the kernel detect, highlight and pick the ``border`` item in sight. True when
    one was taken in place of the face. ``again`` detects what is under the cursor anew."""
    near = border(context, part)
    if not near:
        return False
    selector = context.MainSelector()
    points = picked_points(selector, near)
    wanted = next(
        (
            shape
            for shape, point in zip(near, points, strict=True)
            if point is not None and in_sight(selector, part, view, point)
        ),
        None,
    )
    again()  # the sight checks used the same selector
    if wanted is None:
        return False
    for _ in range(selector.NbPicked() + 1):
        context.HilightNextDetected(view, False)
        owner = context.DetectedOwner()
        if owner is not None and hasattr(owner, "Shape") and owner.Shape().IsSame(wanted):
            return True
    again()
    return False
