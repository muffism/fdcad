"""Places for a sketch whose dimensions the user changed from outside the sketch (D3026).

A rebuild solves a sketch from the places the part keeps, and the solver takes any
answer that fits, so a new value could change a size nobody set (D3024). When the user
changes a value, the places that fit it are worked out once and kept with that change.
The rebuild then starts from an answer and moves nothing. Nothing here runs without
such a change, so parts that are only opened or rebuilt keep their shape.
"""

from __future__ import annotations

import copy
from typing import Any

from fdcad.core import configurations as configs
from fdcad.core.document.model import Document, Feature, Param
from fdcad.core.rebuild.values import refresh_values
from fdcad.core.sketch.model import Arc, Circle, Point, Sketch, sketch_from_data
from fdcad.core.sketch.settle import free_sizes, met, settle
from fdcad.core.sketch.sides import broken_locks
from fdcad.core.sketch.solver import SketchSolveError, solve

#: Where the points of a sketch are, and the radii of its circles, by item.
Places = dict[str, tuple[float, ...]]

#: Larger sketches are left to the rebuild: this runs while the user waits. 177 items
#: take up to 0.1 s and 331 items 0.5 s.
MOST_ITEMS = 200
#: The time grows with the square of the items of a sketch, so their squares are counted
#: over all sketches that one change concerns. The rest is left to the rebuild.
MOST_WORK = 100_000
#: With other configurations a sketch is solved some times more for each one, also where
#: the solver finds no answer, which takes it longest.
CONFIGURATION_WORK = 20
#: The part is copied for each other configuration: that many features in all.
MOST_COPIED = 400
#: Places and sizes closer than this are the same.
SAME = 1e-6


def can_settle(doc: Document) -> bool:
    """False when no sketch of the part can need new places. A node graph sets values
    during the rebuild, so what a sketch must fit is not known before it."""
    return not doc.graphs and any(_suits(f) for f in doc.features)


def settled_places(before: Document, after: Document) -> dict[str, Places]:
    """New places for the sketches that the change from ``before`` to ``after`` gave other
    dimension values, by feature id. Both are copies: their values are worked out here.

    A sketch is left out, and then rebuilds as it always did, when no answer keeps the
    sizes nobody set, or when another configuration would come out worse.
    """
    refresh_values(before)
    refresh_values(after)
    old = {f.id: f for f in before.features}
    others = _Others(before, after)
    work = 0
    out: dict[str, Places] = {}
    for feature in after.features:
        was = old.get(feature.id)
        if was is None or not _suits(was) or not _suits(feature):
            continue
        if _values(was) == _values(feature):
            continue
        items = len(feature.data["entities"])
        if items > MOST_ITEMS:
            continue
        work += items**2 * (1 + CONFIGURATION_WORK * others.kinds(feature.id))
        if work > MOST_WORK:
            break
        try:
            places = _settled(was, feature)
            if places is not None and others.fit(was, places):
                out[feature.id] = places
        except (ValueError, KeyError, SketchSolveError):
            continue  # damaged: the rebuild reports it
    return out


def places_of(feature: Feature) -> Places:
    """The places a sketch feature keeps."""
    out: Places = {}
    for raw in feature.data.get("entities", []):
        if raw.get("type") == "point":
            out[str(raw["id"])] = (raw["x"], raw["y"])
        elif raw.get("type") == "circle":
            out[str(raw["id"])] = (raw["radius"],)
    return out


def put_places(feature: Feature, places: Places) -> None:
    """Give a sketch feature other places. Everything else in it stays."""
    for raw in feature.data.get("entities", []):
        place = places.get(str(raw.get("id")))
        if place is None:
            continue
        if raw.get("type") == "point":
            raw["x"], raw["y"] = place
        elif raw.get("type") == "circle":
            (raw["radius"],) = place


def _suits(feature: Feature) -> bool:
    """A sketch with arcs or circles and its own places. A linked copy has the places of
    another sketch, and a pierced point follows a curve during the rebuild."""
    return (
        feature.type == "sketch"
        and not feature.suppressed
        and not feature.refs.get("derived_from")
        and not feature.refs.get("pierce")
        and bool(feature.data.get("dimensions"))
        and any(
            isinstance(e, dict) and e.get("type") in ("arc", "circle")
            for e in feature.data.get("entities") or []
        )
    )


def _values(feature: Feature) -> dict[str, Any]:
    """What the dimensions and relations of a sketch ask for."""
    out: dict[str, Any] = {}
    for raw in feature.data.get("dimensions", []):
        if isinstance(raw, dict) and raw.get("driving", True) and raw.get("off") is not True:
            param = raw.get("param")
            if isinstance(param, dict):
                param = Param(str(param.get("expr")), param.get("value", 0.0))
            out[str(raw.get("id"))] = param.value if isinstance(param, Param) else None
    out["off"] = [
        i
        for i, raw in enumerate(feature.data.get("relations", []))
        if isinstance(raw, dict) and raw.get("off") is True
    ]
    return out


def _sketch(feature: Feature, places: Places | None = None) -> Sketch:
    """The sketch of a feature, at other places when they are given."""
    sketch = sketch_from_data(feature.data)
    for eid, place in (places or {}).items():
        item = sketch.entities[eid]
        if isinstance(item, Point):
            item.x, item.y = place
        elif isinstance(item, Circle):
            (item.radius,) = place
    return sketch


def _places(sketch: Sketch) -> Places:
    out: Places = {}
    for item in sketch.entities.values():
        if isinstance(item, Point):
            out[item.id] = (item.x, item.y)
        elif isinstance(item, Circle):
            out[item.id] = (item.radius,)
    return out


def _settled(was: Feature, now: Feature) -> Places | None:
    """The places of ``now``, reached from the shape that the part shows with ``was``."""
    shown = _sketch(was)
    if shown.entities.keys() != _sketch(now).entities.keys():
        return None
    if not met(shown) and not solve(shown).solved:
        return None
    sketch = _sketch(now, _places(shown))
    if not settle(sketch) or not met(sketch) or broken_locks(sketch):
        return None
    return _places(sketch)


class _Others:
    """The other configurations of the part, before and after a change.

    The places are shared by all configurations. One that the change does not concern
    must come out exactly as it was. One that takes the new value too must solve when it
    did, and change the sizes nobody set by no more than it would with the old places.
    """

    def __init__(self, before: Document, after: Document) -> None:
        self.before, self.after = before, after
        active = configs.active_name(after)
        self.names = [n for n in configs.names(after) if n != active]
        known = active == configs.active_name(before) and set(self.names) <= set(
            configs.names(before)
        )
        self.usable = known and len(self.names) * len(after.features) <= MOST_COPIED
        self._pairs: list[tuple[Document, Document]] | None = None

    def _sketches(self, fid: str) -> list[tuple[Feature, Feature]]:
        """Sketch ``fid`` before and after, once for each set of values it takes."""
        if not self.names or not self.usable:
            return []
        if self._pairs is None:
            self._pairs = [
                (_in_configuration(self.before, n), _in_configuration(self.after, n))
                for n in self.names
            ]
        out: list[tuple[Feature, Feature]] = []
        seen = []
        for first, second in self._pairs:
            pair = first.feature(fid), second.feature(fid)
            values = _values(pair[0]), _values(pair[1])
            if values not in seen:
                seen.append(values)
                out.append(pair)
        return out

    def kinds(self, fid: str) -> int:
        """How many configurations with values of their own sketch ``fid`` has."""
        return len(self._sketches(fid))

    def fit(self, was: Feature, new: Places) -> bool:
        """True when no other configuration gets a worse shape from the new places."""
        if self.names and not self.usable:
            return False
        old = places_of(was)
        return all(_fits(a, b, old, new) for a, b in self._sketches(was.id))


def _in_configuration(doc: Document, name: str) -> Document:
    work = copy.deepcopy(doc)
    configs.activate(work, name)
    refresh_values(work)
    return work


def _fits(first: Feature, second: Feature, old: Places, new: Places) -> bool:
    """True when a configuration comes out as well from the ``new`` places."""
    today, then = _sketch(second, old), _sketch(second, new)
    solved, still = solve(today).solved, solve(then).solved
    if solved and not still:
        return False
    if _values(first) == _values(second):
        a, b = _places(today), _places(then)
        return solved == still and all(
            abs(x - y) <= SAME for eid in a for x, y in zip(a[eid], b[eid], strict=True)
        )
    shown = _sketch(first, old)
    solve(shown)
    return not solved or _drift(shown, then) <= _drift(shown, today) + SAME


def _drift(shown: Sketch, sketch: Sketch) -> float:
    """How far the radii that no dimension sets are from the ones shown."""
    rounds = [e.id for e in shown.entities.values() if isinstance(e, Circle | Arc)]
    free = free_sizes(sketch)
    return max((abs(shown.radius(e) - sketch.radius(e)) for e in rounds if e in free), default=0.0)
