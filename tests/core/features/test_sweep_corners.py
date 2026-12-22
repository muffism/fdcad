"""Sweep corners: mitre or round at sharp corners of the path (TR137 item 3, D1515)."""

from __future__ import annotations

import math

import pytest

from fdcad.core.document.model import Document, Param, new_document
from fdcad.core.features.base import FeatureState
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.sketch.model import Line, Sketch
from tests.core.features.test_features import add_sketch, body, messages, volume
from tests.core.features.test_sweep import add_sweep, square_profile

ROD = Param("2", 2.0)


def _corner_path(doc: Document) -> str:
    """Up 20 along +Z, then 20 along Y: a square corner."""
    s = Sketch()
    a, b, c = s.add_point(0, 0), s.add_point(-20, 0), s.add_point(-20, 20)
    for p, q in ((a, b), (b, c)):
        eid = s.new_id()
        s.entities[eid] = Line(eid, p, q)
    return add_sketch(doc, s, {"feature": "f4"})


@pytest.mark.parametrize("corners", ["mitre", "round"])
def test_corners_build_a_solid(corners: str) -> None:
    doc = new_document()
    fid = add_sweep(doc, square_profile(doc, 1, 1), _corner_path(doc), corners=corners)
    res = rebuild(doc)
    assert res[fid].state is not FeatureState.ERROR, messages(res[fid])
    got = volume(body(res, fid).shape)
    if corners == "mitre":
        # A mitred square section keeps its area along the centre line: 4 x 40.
        assert got == pytest.approx(160, rel=1e-3)
    else:
        assert got > 4 * 38


def test_an_unknown_corner_is_refused() -> None:
    doc = new_document()
    fid = add_sweep(doc, square_profile(doc, 1, 1), _corner_path(doc), corners="bevel")
    res = rebuild(doc)
    assert res[fid].state is FeatureState.ERROR


def test_smooth_at_a_sharp_corner_is_told() -> None:
    """The kernel's default join gave a wrong shape without a word (D2969). The shape of a
    saved part stays as it was."""
    doc = new_document()
    fid = add_sweep(doc, None, _corner_path(doc), profile_type="circular", diameter=ROD)
    res = rebuild(doc)
    assert res[fid].state is FeatureState.WARNING
    assert "Set Corners to Mitre or Round" in messages(res[fid])
    broken = volume(body(res, fid).shape)
    doc.feature(fid).params["corners"] = "mitre"
    res = rebuild(doc)
    assert res[fid].state is FeatureState.OK
    whole = volume(body(res, fid).shape)
    assert whole == pytest.approx(math.pi * 40, rel=1e-3) and broken < 0.8 * whole


def test_a_smooth_path_is_not_told_about_corners() -> None:
    doc = new_document()
    s = Sketch()
    ends = s.add_point(0, 0), s.add_point(-20, 0)
    s.entities["line"] = Line("line", *ends)
    fid = add_sweep(doc, square_profile(doc, 1, 1), add_sketch(doc, s, {"feature": "f4"}))
    assert rebuild(doc)[fid].state is FeatureState.OK


def test_a_new_sweep_starts_with_mitred_corners() -> None:
    from fdcad.ui.main_window.new_feature import phase2_feature

    assert phase2_feature(new_document(), "sweep", "boss").params["corners"] == "mitre"
