"""Open end points of a sketch's profiles (TR341 item 1, D964).

An end point that only one curve uses (coincident and overlapping points count as
one) leaves its contour open, so a feature built on the sketch would fail there.
The canvas marks these points while you draw. Construction curves do not count.
No Qt.
"""

from __future__ import annotations

from collections import defaultdict

from fdcad.core.sketch.model import Sketch, curve_ends
from fdcad.core.sketch.topology import _Nodes


def closed_loop(sketch: Sketch, eid: str) -> list[str]:
    """The curves of the outline that curve ``eid`` closes, itself first. Empty when it
    closes none, or when another curve meets the outline at one of its corners (then the
    curve only joins points of an outline that is there already). Construction curves do
    not count."""
    nodes = _Nodes(sketch)
    ends: dict[str, tuple[str, str]] = {}
    users: dict[str, list[str]] = defaultdict(list)
    for curve in sketch.curves():
        pair = None if getattr(curve, "construction", False) else curve_ends(curve)
        if pair is None:
            continue
        ends[curve.id] = (nodes.find(pair[0]), nodes.find(pair[1]))
        for node in ends[curve.id]:
            users[node].append(curve.id)
    if eid not in ends:
        return []
    start, node = ends[eid]
    loop = [eid]
    while node != start:
        if len(users[node]) != 2:
            return []
        first, second = users[node]
        following = second if first == loop[-1] else first
        if following in loop:
            return []
        loop.append(following)
        a, b = ends[following]
        node = b if a == node else a
    return loop if len(loop) > 1 and len(users[start]) == 2 else []


def open_end_points(sketch: Sketch) -> list[str]:
    """One point id per open end, in curve order."""
    nodes = _Nodes(sketch)
    users: dict[str, list[str]] = defaultdict(list)
    first: dict[str, str] = {}
    for curve in sketch.curves():
        if getattr(curve, "construction", False):
            continue
        ends = curve_ends(curve)
        if ends is None:
            continue
        for pid in ends:
            node = nodes.find(pid)
            users[node].append(curve.id)
            first.setdefault(node, pid)
    return [first[node] for node, found in users.items() if len(found) == 1]
