"""Roof (TR258 item 1, D2414)."""

from __future__ import annotations

import math
from typing import Any

import pytest

from fdcad.core.document.model import Feature, Param, new_document
from fdcad.core.features.base import FeatureState
from fdcad.core.features.solids import solids
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.sketch.model import Arc, Circle, Line, Sketch
from tests.core.features.test_features import add_sketch, messages, rect, volume
from tests.core.features.test_stone_sprue import _box


def _roof(sketch: Sketch, **params: object) -> tuple[Any, str]:
    doc = new_document()
    sk = add_sketch(doc, sketch, {"feature": "f2"})
    fid = doc.new_feature_id()
    doc.features.append(
        Feature(fid, "roof", "Roof 1", params=dict(params), refs={"sketch": {"feature": sk}})
    )
    return doc, fid


def _built(doc: Any, fid: str) -> Any:
    return rebuild(doc)[fid]


def test_a_hip_roof_over_a_rectangle() -> None:
    s = Sketch()
    rect(s, 0, 0, 40, 20)
    doc, fid = _roof(s, slope=Param("45", math.radians(45)))
    res = _built(doc, fid)
    assert res.state is not FeatureState.ERROR, messages(res)
    hip = 20 * 10 / 2 * 20 + 20 * 20 * 10 / 3  # the middle prism and the two end halves
    assert volume(res.body.shape) == pytest.approx(hip, rel=1e-6)
    assert _box(res.body.shape)[5] == pytest.approx(10.0, abs=1e-6)
    names = {n.rsplit("/", 1)[1] for n, _f in res.body.faces}
    assert names == {"base", "slope"}


def test_an_l_shaped_outline_and_a_flat_top() -> None:
    s = Sketch()
    pts = [(0, 0), (40, 0), (40, 10), (10, 10), (10, 40), (0, 40)]
    ids = [s.add_point(x, y) for x, y in pts]
    for a, b in zip(ids, ids[1:] + ids[:1], strict=True):
        eid = s.new_id()
        s.entities[eid] = Line(eid, a, b)
    doc, fid = _roof(s, slope=Param("30", math.radians(30)))
    res = _built(doc, fid)
    assert res.state is not FeatureState.ERROR, messages(res)
    peak = _box(res.body.shape)[5]
    # The highest point is over the corner square, as far from the outer walls as from
    # the inside corner (10, 10): p = sqrt(2) (10 - p).
    p = 10 * math.sqrt(2) / (1 + math.sqrt(2))
    assert peak == pytest.approx(p * math.tan(math.radians(30)), abs=1e-3)
    full = volume(res.body.shape)
    doc.feature(fid).params["max_height"] = Param("2", 2.0)
    res = _built(doc, fid)
    assert res.state is not FeatureState.ERROR, messages(res)
    assert volume(res.body.shape) < full
    assert _box(res.body.shape)[5] == pytest.approx(2.0, abs=1e-6)
    doc.feature(fid).params["slope"] = Param("90", math.radians(90))
    res = _built(doc, fid)
    assert res.state is FeatureState.ERROR and "1 to 85 degrees" in messages(res)


RISE = math.tan(math.radians(30))


def _circle(sketch: Sketch, x: float, y: float, r: float) -> None:
    eid = sketch.new_id()
    sketch.entities[eid] = Circle(eid, sketch.add_point(x, y), r)


def _made(sketch: Sketch, **params: object) -> tuple[Any, str, Any]:
    doc, fid = _roof(sketch, slope=Param("30", math.radians(30)), **params)
    return doc, fid, _built(doc, fid)


def _courtyard() -> Sketch:
    s = Sketch()
    rect(s, 0, 0, 40, 30)
    rect(s, 12, 10, 22, 18)
    return s


#: The distance to the nearest edge summed over 9 million points, worked out without the
#: kernel, times the slope.
COURTYARD = 2185.456


def test_a_courtyard_has_the_right_volume() -> None:
    """The kernel lost a piece of the full cones at the inside corners (D2996)."""
    _doc, _fid, res = _made(_courtyard(), build="exact")
    assert res.state is FeatureState.OK, messages(res)
    assert volume(res.body.shape) == pytest.approx(COURTYARD, rel=1e-5)


def test_a_saved_courtyard_keeps_its_shape_and_offers_the_right_one() -> None:
    from fdcad.core.features.fixes import fixed_feature

    doc, fid, res = _made(_courtyard())
    assert volume(res.body.shape) == pytest.approx(2270.3735, rel=1e-5)
    issue = next(i for i in res.issues if i.code == "roof_build")
    feature = fixed_feature(doc, fid, issue.fixes[0])
    assert feature is not None and feature.params["build"] == "exact"
    doc.features[-1] = feature
    res = _built(doc, fid)
    assert res.state is FeatureState.OK, messages(res)
    assert volume(res.body.shape) == pytest.approx(COURTYARD, rel=1e-5)


@pytest.mark.parametrize("params", [{}, {"build": "exact"}])
def test_a_round_roof_takes_seconds(params: dict[str, object]) -> None:
    """A circle took minutes. The roof is one cone; a saved one keeps its shape."""
    import time

    s = Sketch()
    _circle(s, 0, 0, 10)
    start = time.monotonic()
    _doc, _fid, res = _made(s, **params)
    assert time.monotonic() - start < 15  # about 1 s
    warned = [i.fixes[0].data for i in res.issues if i.code == "roof_build"]
    assert warned == ([] if params else [{"param": "build", "choice": "exact"}])
    cone = math.pi * 10**2 * 10 * RISE / 3
    got = volume(res.body.shape)
    if params:
        assert got == pytest.approx(cone, rel=1e-6)
        assert len(solids(res.body.shape)) == 1 and len(res.body.faces) == 2
    else:
        # 16 straight pieces stand for the circle, with a loose chip beside each.
        assert got == pytest.approx(578.2146, rel=1e-5)
        assert len(solids(res.body.shape)) == 17


def test_a_flat_top_over_a_hole() -> None:
    s = Sketch()
    rect(s, 0, 0, 40, 30)
    _circle(s, 20, 15, 5)
    _doc, _fid, res = _made(s, build="exact", max_height=Param("2", 2.0))
    assert res.state is FeatureState.OK, messages(res)
    assert _box(res.body.shape)[5] == pytest.approx(2.0, abs=1e-6)


def test_a_long_roof_says_so_before_it_starts() -> None:
    from fdcad.core.features.base import REGISTRY, BuildContext, FeatureError
    from fdcad.core.rebuild import remote
    from fdcad.core.rebuild.engine import RebuildEngine

    s = Sketch()
    rect(s, 0, 0, 210, 210)
    for k in range(49):
        _circle(s, 15 + 30 * (k % 7), 15 + 30 * (k // 7), 4)
    doc, fid = _roof(s, build="exact")
    feature, kind = doc.feature(fid), REGISTRY["roof"]
    assert kind.seconds_from_sketch(feature, doc) > remote.REMOTE_SECONDS
    assert remote.estimate(RebuildEngine(), doc, {}) > remote.REMOTE_SECONDS
    ctx = BuildContext(doc, None, {}, {}, lambda: False)
    with pytest.raises(FeatureError, match="no preview"):
        kind.tool(feature, ctx)


#: Two outlines the kernel breaks when all cutters are in one call.
NOTCHES = [(0.0, 0.0), (0.0, 20.0), (8.0, 20.0), (8.0, 14.0), (16.0, 14.0), (16.0, 26.0)]
NOTCHES += [(24.0, 26.0), (24.0, 14.0), (27.0, 14.0), (27.0, 26.0), (30.0, 26.0), (30.0, 0.0)]
STAR = [(16.953, 2.364), (-13.846, 20.507), (-24.058, 2.397), (-23.421, -1.769)]
STAR += [(2.534, -13.566), (4.622, -14.582), (14.96, -20.654), (7.83, -10.865), (23.133, -3.824)]


@pytest.mark.parametrize(
    "points",
    [
        NOTCHES,
        STAR,
    ],
)
def test_the_roof_matches_the_volume_worked_out(points: list[tuple[float, float]]) -> None:
    from fdcad.core.features.roof_shape import area_moment, outline

    s = Sketch()
    ids = [s.add_point(x, y) for x, y in points]
    for a, b in zip(ids, ids[1:] + ids[:1], strict=True):
        eid = s.new_id()
        s.entities[eid] = Line(eid, a, b)
    _doc, _fid, res = _made(s, build="exact")
    assert res.state is FeatureState.OK, messages(res)
    pieces = [(a, b, None) for a, b in zip(points, points[1:] + points[:1], strict=True)]
    right = RISE * area_moment(outline(pieces))
    assert volume(res.body.shape) == pytest.approx(right, rel=1e-3)


def test_a_slot_with_a_hole_is_one_body() -> None:
    """Lines that run into arcs, and a round courtyard: the volume is worked out by hand."""
    s = Sketch()
    a, b, c, d = (s.add_point(x, y) for x, y in ((-20, -10), (20, -10), (20, 10), (-20, 10)))
    left, right = s.add_point(-20, 0), s.add_point(20, 0)
    for one, two in ((a, b), (c, d)):
        eid = s.new_id()
        s.entities[eid] = Line(eid, one, two)
    for centre, one, two in ((right, b, c), (left, d, a)):
        eid = s.new_id()
        s.entities[eid] = Arc(eid, centre, one, two)
    _doc, _fid, res = _made(s, build="exact")
    assert res.state is FeatureState.OK, messages(res)
    by_hand = RISE * (40 * 10 * 10 + math.pi * 10**3 / 3)
    assert volume(res.body.shape) == pytest.approx(by_hand, rel=1e-6)
    assert len(solids(res.body.shape)) == 1


def test_an_edge_at_the_height_of_a_corner() -> None:
    """The far corner lies level with the middle of an edge: the side of that edge was
    told wrong, and a good roof was refused."""
    from fdcad.core.features.roof_shape import area_moment, outline

    h = 10 * math.sqrt(3)
    points = [(20.0, 1e-15), (-10.0, h), (-10.0, -h), (20.0, -1e-15)]
    pieces = [(points[0], points[1]), (points[1], points[2]), (points[2], points[3])]
    third = 60 * h / 2 * 10 / 3  # the area times a third of the inner radius
    found = area_moment(outline([(p, q, None) for p, q in pieces]))
    assert found == pytest.approx(third, rel=1e-3)


def test_a_round_roof_is_quick_while_the_window_is_busy() -> None:
    """The depth was found in thousands of small steps, and each waited for Python's lock:
    with the mouse moving, 0.2 s became 10 s."""
    import threading
    import time

    s = Sketch()
    _circle(s, 0, 0, 25)
    doc, fid = _roof(s, build="exact")
    stop = threading.Event()

    def busy() -> None:
        while not stop.is_set():
            sum(range(2000))

    window = threading.Thread(target=busy, daemon=True)
    window.start()
    try:
        start = time.monotonic()
        assert _built(doc, fid).state is FeatureState.OK
        took = time.monotonic() - start
    finally:
        stop.set()
        window.join()
    assert took < 5  # about 1 s
