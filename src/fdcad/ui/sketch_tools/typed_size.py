"""Sizes typed while a shape is being drawn (TOOL_SPEC T15.6, DECISIONS D444).

Typing a number while a line, rectangle, circle, arc or slot is being drawn
opens the value box for its length, size or radius. Enter locks that size and,
when it is the last one the step needs, places the step at once in the direction
the preview shows (D2950). Until then the shape follows the cursor for its
direction, but its size stays. A finished shape gets the matching driving
dimension with the typed text, in the same undo step, as if Smart Dimension had
been used.

The locks live on the tool (``tool.locks``: target name to Param). Pure
Python, no Qt.
"""

from __future__ import annotations

import math
from typing import Any

from fdcad.core.document.model import Param
from fdcad.core.sketch.model import Arc, Line, Point, entity_points
from fdcad.ui.sketch_tools.geometry import Vec, dist
from fdcad.ui.sketch_tools.inference import Snap

LINES = ("line", "centerline", "midpoint_line")
RECTANGLES = ("corner_rectangle", "center_rectangle")
ROUND = ("circle", "center_arc")
STRAIGHT_SLOTS = ("straight", "centre_straight")
#: Three click shapes (D511): the width after the first click, the height after the second.
THREE_POINT = ("three_point_corner_rectangle", "three_point_center_rectangle", "parallelogram")


def size_target(tool: Any) -> str | None:
    """What a typed number sets now: "length", "width", "height", "radius" or None."""
    if tool is None:
        return None
    count = len(tool.clicks)
    locks = tool.locks
    name = tool.name
    if name in LINES:
        return "length" if count == 1 and not getattr(tool, "arc_mode", False) else None
    if name in RECTANGLES and count == 1:
        return "height" if "width" in locks and "height" not in locks else "width"
    if name in ROUND and count == 1:
        return "radius"
    if name in THREE_POINT:
        return {1: "width", 2: "height"}.get(count)
    if name == "slot" and getattr(tool, "kind", "") in STRAIGHT_SLOTS:
        return {1: "length", 2: "width"}.get(count)
    return None


def next_target(tool: Any) -> str | None:
    """The size to ask for after one was locked: a rectangle's other side, else None."""
    if tool.name in RECTANGLES and len(tool.clicks) == 1:
        return next((side for side in ("height", "width") if side not in tool.locks), None)
    return None


def points_somewhere(tool: Any, target: str | None) -> bool:
    """True when the preview shows where the step goes once ``target`` is typed (D2950).

    A circle, a rectangle and a slot's width need no direction. Anything else needs
    the mouse away from the last click, or there is no direction to follow yet. The
    mouse counts, not the cursor: a typed size has moved that one already.
    """
    if tool.aim is None or not tool.clicks:
        return False
    if target is not None and (
        tool.name == "circle"
        or tool.name in RECTANGLES
        or (tool.name == "slot" and target == "width")
    ):
        return True
    at: Vec = tool.aim.xy
    last: Vec = tool.clicks[-1].xy
    reach = float(tool.tolerance)
    if tool.name in RECTANGLES:
        gaps = {"width": abs(at[0] - last[0]), "height": abs(at[1] - last[1])}
        return all(gap > reach for side, gap in gaps.items() if side not in tool.locks)
    if tool.name == "center_arc" and len(tool.clicks) == 2:
        # The arc ends on its circle, at the angle of the mouse.
        middle: Vec = tool.clicks[0].xy
        out, radius = dist(at, middle), dist(last, middle)
        if out < 1e-12:
            return False
        k = radius / out
        end = (middle[0] + (at[0] - middle[0]) * k, middle[1] + (at[1] - middle[1]) * k)
        return dist(end, last) > reach
    if tool.name in THREE_POINT and len(tool.clicks) == 2:
        a: Vec = tool.clicks[0].xy
        length = dist(a, last)
        side = (last[0] - a[0]) * (at[1] - a[1]) - (last[1] - a[1]) * (at[0] - a[0])
        return length > 1e-12 and abs(side) / length > reach
    return dist(at, last) > reach


def can_place(tool: Any) -> bool:
    """True when Enter or a click can place the step: the mouse shows where it goes. A
    size that was typed says how long, not which way."""
    target = size_target(tool)
    return points_somewhere(tool, target if target in tool.locks else None)


def direction_note(tool: Any) -> str:
    """What to do when :func:`can_place` is False."""
    from fdcad.ui.sketch_tools import tool_text

    if len(tool.clicks) == 2 and tool.name in THREE_POINT:
        return tool_text.SIZE_FLAT
    if len(tool.clicks) == 2 and tool.name == "center_arc":
        return tool_text.SIZE_NO_TURN
    return tool_text.SIZE_DIRECTION


def _along(start: Vec, snap: Snap, length: float) -> Snap:
    """The point ``length`` from ``start`` towards the cursor. On it there is no direction,
    so the snap stays as it is."""
    dx, dy = snap.x - start[0], snap.y - start[1]
    n = math.hypot(dx, dy)
    if n < 1e-12:
        return snap
    at = (start[0] + dx / n * length, start[1] + dy / n * length)
    if dist(at, snap.xy) < 1e-9:
        return snap
    return Snap("free", at[0], at[1])


def _land(tool: Any, snap: Snap) -> Snap:
    """A typed length that ends exactly on a sketch point joins it, as a click there
    does: the last line of a loop closes it (D2952). With snapping off it stays free."""
    if snap.kind == "point" or not tool.snapping:
        return snap
    for p in tool.edit.sketch.entities.values():
        if isinstance(p, Point) and dist((p.x, p.y), snap.xy) < 1e-4:
            return Snap("point", p.x, p.y, [("coincident", [p.id])], target=p.id)
    return snap


def _slot_ends(tool: Any) -> tuple[Vec, Vec]:
    first, second = tool.clicks[0].xy, tool.clicks[1].xy
    if tool.kind == "centre_straight":
        return (2 * first[0] - second[0], 2 * first[1] - second[1]), second
    return first, second


def _beside(a: Vec, b: Vec, snap: Snap, gap: float) -> Snap:
    """The point ``gap`` to the cursor's side of the line through ``a`` and ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-12:
        return snap
    ux, uy = dx / n, dy / n
    t = (snap.x - a[0]) * ux + (snap.y - a[1]) * uy
    side = (snap.x - a[0]) * -uy + (snap.y - a[1]) * ux
    sign = 1.0 if side >= 0 else -1.0
    at = (a[0] + t * ux - uy * gap * sign, a[1] + t * uy + ux * gap * sign)
    return Snap("free", at[0], at[1])


def constrain(tool: Any, snap: Snap) -> Snap:
    """``snap`` moved so the shape has the locked sizes. Unchanged without locks."""
    locks: dict[str, Param] = tool.locks
    if not locks or not tool.clicks:
        return snap
    count = len(tool.clicks)
    start = tool.clicks[0].xy
    name = tool.name
    if name in LINES and count == 1 and "length" in locks and not getattr(tool, "arc_mode", False):
        # A midpoint line starts at its middle, so its end is half the length away.
        share = 0.5 if name == "midpoint_line" else 1.0
        return _land(tool, _along(start, snap, locks["length"].value * share))
    if name == "circle" and count == 1 and "radius" in locks and snap.xy == start:
        return Snap("free", start[0] + locks["radius"].value, start[1])  # any way will do
    if name in ROUND and count == 1 and "radius" in locks:
        return _along(start, snap, locks["radius"].value)
    if name in RECTANGLES and count == 1:
        half = 0.5 if name == "center_rectangle" else 1.0
        x, y = snap.xy
        if "width" in locks:
            x = start[0] + math.copysign(locks["width"].value * half, (x - start[0]) or 1.0)
        if "height" in locks:
            y = start[1] + math.copysign(locks["height"].value * half, (y - start[1]) or 1.0)
        return snap if (x, y) == snap.xy else Snap("free", x, y)
    if name in THREE_POINT:
        return _three_point(tool, snap, locks)
    if name == "slot" and getattr(tool, "kind", "") in STRAIGHT_SLOTS:
        if count == 1 and "length" in locks:
            share = 0.5 if tool.kind == "centre_straight" else 1.0
            return _along(start, snap, locks["length"].value * share)
        if count == 2 and "width" in locks:
            a, b = _slot_ends(tool)
            return _beside(a, b, snap, locks["width"].value / 2)
    return snap


def _three_point(tool: Any, snap: Snap, locks: dict[str, Param]) -> Snap:
    """The second or third point of a D511 shape moved to its locked width or height."""
    count = len(tool.clicks)
    share = 0.5 if tool.name == "three_point_center_rectangle" else 1.0
    if count == 1 and "width" in locks:
        return _along(tool.clicks[0].xy, snap, locks["width"].value * share)
    if count == 2 and "height" in locks:
        a, b = tool.clicks[0].xy, tool.clicks[1].xy
        if tool.name == "parallelogram":
            return _along(b, snap, locks["height"].value)
        return _beside(a, b, snap, locks["height"].value * share)
    return snap


def rounded_sides(tool: Any) -> list[list[str]]:
    """The sides a rounded rectangle's width and height run between, or nothing for one
    with sharp corners. Its sides stop at the rounds, so they are shorter than its size
    (D2955)."""
    drawn: list[str] = tool.drawn
    if tool.name in RECTANGLES and len(drawn) == 4 and float(getattr(tool, "round", 0.0)) > 0:
        return opposite_sides(drawn)
    return []


def opposite_sides(sides: list[str]) -> list[list[str]]:
    """The two sides a rectangle's width runs between, then those of its height."""
    return [[sides[3], sides[1]], [sides[0], sides[2]]]


def dimensions(tool: Any) -> list[tuple[str, list[str], Param]]:
    """The dimensions a just finished shape gets for its locked sizes: (type, ids, value)."""
    locks: dict[str, Param] = tool.locks
    drawn: list[str] = tool.drawn
    sk = tool.edit.sketch
    if not locks or not drawn:
        return []
    out: list[tuple[str, list[str], Param]] = []
    name = tool.name
    if name in LINES and "length" in locks and isinstance(sk.entities.get(drawn[0]), Line):
        out.append(("distance", [drawn[0]], locks["length"]))
    elif (name in RECTANGLES or name in THREE_POINT) and len(drawn) >= 2:
        across = rounded_sides(tool)
        for at, size in enumerate(("width", "height")):
            if size in locks:
                out.append(("distance", across[at] if across else [drawn[at]], locks[size]))
    elif name in ROUND and "radius" in locks:
        out.append(("radius", [drawn[0]], locks["radius"]))
    elif name == "slot":
        axis = getattr(tool, "axis", None)
        if "length" in locks and isinstance(axis, str) and axis in sk.entities:
            out.append(("distance", [axis], locks["length"]))
        arcs = [cid for cid in drawn if isinstance(sk.entities.get(cid), Arc)]
        if "width" in locks and arcs:
            out.append(("diameter", [arcs[0]], locks["width"]))
    return out


#: The dimension line of a side stands this many pick distances outside the shape.
_LABEL_GAP = 2.4


def label_place(tool: Any, dtype: str, ids: list[str]) -> Vec | None:
    """Where the text of a typed size goes so it stays outside the shape: beside a
    rectangle's side, below a slot, or for the next line of a chain on the side away
    from the line before it. None leaves it to the automatic place."""
    sk = tool.edit.sketch
    line = sk.entities.get(ids[0])
    if dtype != "distance" or not isinstance(line, Line):
        return None
    across = rounded_sides(tool)
    if ids in across:  # the text stands beside the side it measures
        line = tool.edit.line(tool.drawn[across.index(ids)])
    a, b = sk.xy(line.p1), sk.xy(line.p2)
    if tool.name in LINES:
        corners = _line_before(tool, line)
    else:
        others = [sk.entities[i] for i in tool.drawn if i != line.id]
        corners = [sk.xy(p) for other in others for p in entity_points(other)]
    length = dist(a, b)
    if not corners or length < 1e-12:
        return None
    nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
    sides = [(x - a[0]) * nx + (y - a[1]) * ny for x, y in corners]
    # With its own side counted: rounded corners keep the others short of it.
    low, high = min(0.0, *sides), max(0.0, *sides)
    # The shape lies between ``low`` and ``high`` across the line: go past the near end.
    out = low - _reach(tool) if high > -low else high + _reach(tool)
    if tool.name == "slot":  # its line runs through the middle
        out = -(tool.locks["width"].value / 2 if "width" in tool.locks else high) - _reach(tool)
    return (a[0] + b[0]) / 2 + nx * out, (a[1] + b[1]) / 2 + ny * out


def _line_before(tool: Any, line: Line) -> list[Vec]:
    """The ends of the line that ``line`` goes on from, or nothing when there is none or
    both run the same way."""
    sk = tool.edit.sketch
    a, b = sk.xy(line.p1), sk.xy(line.p2)
    for other in sk.entities.values():
        if other.id == line.id or not isinstance(other, Line):
            continue
        start, end = sk.xy(other.p1), sk.xy(other.p2)
        if dist(end, a) > 1e-6:
            continue
        cross = (b[0] - a[0]) * (start[1] - a[1]) - (b[1] - a[1]) * (start[0] - a[0])
        if abs(cross) > 1e-3 * dist(a, b) * dist(a, start):
            return [start, end]
    return []


def _reach(tool: Any) -> float:
    return float(tool.tolerance) * _LABEL_GAP


def add_dimensions(tool: Any) -> list[str]:
    """Add the dimensions of the locked sizes to the sketch. The caller checkpoints.

    A dimension that would over define the sketch becomes a reference one (T11.5).
    Returns the new dimension ids.
    """
    added: list[str] = []
    failed = 0
    references: list[str] = []
    # A typed size takes the place of the one Add dimensions gave the slot (D2956).
    own: dict[str, str] = getattr(tool, "own_dimensions", {})
    spare = {did for size, did in own.items() if size in tool.locks}
    sketch = tool.edit.sketch
    sketch.dimensions = [d for d in sketch.dimensions if d.id not in spare]
    tool.edit.refresh(full=False)
    # So a size gives way only to what is needed (D2952, D3020).
    given: list[str] = tool.edit.drop_spare_directions()
    for dtype, ids, param in dimensions(tool):
        try:
            place = label_place(tool, dtype, ids)
            dim = tool.edit.add_dimension(
                dtype, ids, Param(param.expr, param.value), place, keep_label=place is not None
            )
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            failed += 1
            continue
        if tool.edit.make_reference_if_over(dim.id):
            references.append(param.expr)
        added.append(dim.id)
    # Both happened without a word (audit D2 item 13, D743).
    from fdcad.ui.sketch_tools.edit import loop_note
    from fdcad.ui.sketch_tools.tool_text import TYPED_NOT_DIMENSIONED, TYPED_REFERENCE

    if failed:
        tool.edit.note = TYPED_NOT_DIMENSIONED.format(n=failed)
    elif given:
        tool.edit.note = loop_note(given + references)
    elif references:
        tool.edit.note = TYPED_REFERENCE.format(n=len(references))
    return added
