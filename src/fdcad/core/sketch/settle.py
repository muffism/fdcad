"""Take a changed dimension without disturbing the sizes nobody set (D3024).

The solver takes any answer that fits. With arcs that answer is often far from the
drawn shape: a slot got another width when a dimension moved it, or the change was
refused. So the user's own change is first tried with the arcs held: moved as they
are, then with their radii. Only when that does not fit is the solver left alone.
Rebuilds never come here, so saved parts keep their shape. A value changed outside the
sketch comes here through ``core/rebuild/settled.py`` (D3026).
"""

from __future__ import annotations

import planegcs

from fdcad.core.sketch.model import Arc, Circle, Line, Point, Sketch
from fdcad.core.sketch.solver import (
    SketchSolveError,
    _build,
    _Builder,
    _components,
    crossed_sides,
)

Vec = tuple[float, float]

#: A dimension or relation further off than this is not met.
UNMET = 1e-7
#: How often held radii that the change needs are let go before the solver is left alone.
TRIES = 3
#: With more free radii than this in one group, finding the ones a change needs takes
#: seconds (0.2 s for 8 slots, 22 s for 40), so the solver is left alone.
MOST_HELD = 8
#: The solver's ways, tried in turn. Each finds answers that the other one misses.
WAYS = (planegcs.Algorithm.DogLeg, planegcs.Algorithm.LevenbergMarquardt)


def settle(sketch: Sketch) -> bool:
    """Move ``sketch`` to its changed relations and dimensions with the free arcs and
    circles kept.

    False when nothing had to move or no such answer exists; nothing has moved then.
    """
    if not any(isinstance(e, Circle | Arc) for e in sketch.entities.values()):
        return False  # lines move the least they can by themselves
    moved = False
    for group in _components(sketch):
        if not any(isinstance(e, Circle | Arc) for e in group.entities.values()):
            continue
        before = _places(group)
        try:
            done = not _met(_build(group)) and _settle_group(group, before)
            done = done and not crossed_sides(group)  # the solve keeps the sides (D3076)
        except SketchSolveError:
            done = False  # an item names something unsuitable: the solve reports it
        if not done:
            _put_back(group, before)
        moved = done or moved
    return moved


def met(sketch: Sketch) -> bool:
    """True when every relation and dimension of ``sketch`` is met where it stands."""
    return _met(_build(sketch))


def _settle_group(group: Sketch, before: _Places) -> bool:
    _shift_arcs(group, before)
    if _met(_build(group)):
        return True
    _put_back(group, before)
    sizes = free_sizes(group)
    if len(sizes) > MOST_HELD:
        return False
    for _try in range(TRIES):
        b, holds = _held(group, sizes)
        conflicting = [int(t) for t in b.s.diagnose().conflicting]
        if not conflicting:
            return _solve_held(group, sizes)
        needed = {holds[t] for t in conflicting if t in holds}
        for eid in needed:  # the change is about these radii, so they are let go
            del sizes[eid]
        if not needed or not sizes:
            return False  # looking for an answer that does not exist takes long
    return False


def free_sizes(group: Sketch) -> dict[str, float]:
    """The radii that no dimension sets, one for each set of equal ones: holding a radius
    twice makes the solver's search for conflicts very slow."""
    rounds = {e.id for e in group.entities.values() if isinstance(e, Circle | Arc)}
    done = {eid for d in group.dimensions if d.type in ("radius", "diameter") for eid in d.entities}
    ties = [
        rounds & set(rel.entities)
        for rel in group.relations
        if rel.type in ("equal", "coradial") and not rel.off
    ]
    out = {}
    for eid in sorted(rounds):
        same, size = {eid}, 0
        while len(same) > size:
            size = len(same)
            same = same.union(*(tie for tie in ties if tie & same))
        if not same & done:
            out[eid] = group.radius(eid)
        done |= same
    return out


def _shift_arcs(group: Sketch, before: _Places) -> None:
    """Move the points to the new values with every arc carried along as it is. Without
    the arcs themselves this is nearly linear, so it also works for long ways. A line
    that would vanish or turn round is carried along as well: a slot whose one end is
    moved past the other one moves as a whole."""
    arcs = {e.id for e in group.entities.values() if isinstance(e, Arc)}
    if not arcs:
        return
    rest = Sketch(
        entities={k: v for k, v in group.entities.items() if k not in arcs},
        relations=[r for r in group.relations if not arcs & set(r.entities)],
        dimensions=[d for d in group.dimensions if not arcs & set(d.entities)],
    )
    pairs = [
        (arc.center, end)
        for arc in group.entities.values()
        if isinstance(arc, Arc)
        for end in (arc.start, arc.end)
    ]
    lines = [(e.p1, e.p2) for e in group.entities.values() if isinstance(e, Line)]
    for _try in range(TRIES):
        if not _shifted(rest, pairs):
            return
        old = before[0]
        turned = [
            (a, b)
            for a, b in lines
            if (a, b) not in pairs and _turned(old[a], old[b], group.xy(a), group.xy(b))
        ]
        if not turned:
            return
        pairs += turned
        _put_back(group, before)


def _shifted(rest: Sketch, pairs: list[tuple[str, str]]) -> bool:
    """Solve ``rest`` with the way from the first to the second point of each pair kept."""
    for way in WAYS:
        b = _build(rest)
        for first, second in pairs:
            a, c = b.s.get_point_param_ids(b.points[first]), rest.xy(first)
            z, d = b.s.get_point_param_ids(b.points[second]), rest.xy(second)
            for axis in (0, 1):
                b.s.difference(a[axis], z[axis], b.s.add_fixed_param(d[axis] - c[axis]))
        if b.s.diagnose().conflicting:
            return False  # an arc has to change, and looking for an answer takes long
        if _finish(b, way):
            return True
    return False


def _turned(a: Vec, b: Vec, new_a: Vec, new_b: Vec) -> bool:
    """True when the way from ``a`` to ``b`` vanished or points the other way now."""
    old = (b[0] - a[0], b[1] - a[1])
    new = (new_b[0] - new_a[0], new_b[1] - new_a[1])
    size = old[0] ** 2 + old[1] ** 2
    return size > 0.0 and old[0] * new[0] + old[1] * new[1] < 1e-6 * size


def _held(group: Sketch, sizes: dict[str, float]) -> tuple[_Builder, dict[int, str]]:
    """The solver's sketch with the radii ``sizes`` held, and which hold is whose."""
    b = _build(group)
    holds = {}
    for eid, size in sizes.items():
        hold = b.s.set_circle_radius if eid in b.circles else b.s.set_arc_radius
        holds[int(hold(b.round_id(eid), size))] = eid
    return b, holds


def _solve_held(group: Sketch, sizes: dict[str, float]) -> bool:
    """Solve with the radii ``sizes`` held."""
    return any(_finish(_held(group, sizes)[0], way) for way in WAYS)


def _finish(b: _Builder, way: planegcs.Algorithm) -> bool:
    """Solve and take the answer when every relation and dimension is met."""
    b.s.solve(way)
    if not _met(b):
        return False  # the solver also calls it done where it only found the nearest miss
    b.write_back()
    return True


def _met(b: _Builder) -> bool:
    return all(abs(b.s.constraint_error(planegcs.ConstraintTag(t))) <= UNMET for t in b.tags)


#: The places of the points and the radii of the circles of a group.
_Places = tuple[dict[str, tuple[float, float]], dict[str, float]]


def _places(group: Sketch) -> _Places:
    ents = group.entities.values()
    return (
        {e.id: (e.x, e.y) for e in ents if isinstance(e, Point)},
        {e.id: e.radius for e in ents if isinstance(e, Circle)},
    )


def _put_back(group: Sketch, places: _Places) -> None:
    for pid, (x, y) in places[0].items():
        point = group.point(pid)
        point.x, point.y = x, y
    for eid, radius in places[1].items():
        circle = group.entities[eid]
        assert isinstance(circle, Circle)
        circle.radius = radius
