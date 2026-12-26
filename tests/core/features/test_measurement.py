"""Saved measurements in formulas (TR190, TR191, D818)."""

from __future__ import annotations

import pytest

from fdcad.core.document.model import Feature, Param
from fdcad.core.equations import solve
from fdcad.core.features.base import FeatureState
from fdcad.core.naming.select import reference_for
from fdcad.core.rebuild.runner import rebuild
from tests.core.features.test_features import body, plate


def test_a_distance_follows_the_part_and_feeds_a_formula() -> None:
    doc, ext = plate()  # 10 thick
    b = body(rebuild(doc), ext)
    top, bottom = b.face(f"{ext}/cap/end"), b.face(f"{ext}/cap/start")
    fid = doc.new_feature_id()
    doc.features.append(
        Feature(
            fid,
            "measurement",
            "Measurement 1",
            refs={"items": [reference_for(b, top), reference_for(b, bottom)]},
        )
    )
    res = rebuild(doc)[fid]
    assert res.state is FeatureState.OK, res.issues
    assert res.extras["distance"] == pytest.approx(10)
    assert res.extras["label"][0].startswith("Measurement 1: 10")
    assert res.extras["reference"] is not None
    assert solve(doc).namespace["distance@Measurement 1"][1] == pytest.approx(10)
    doc.feature(ext).params["depth"] = Param("12", 12.0)
    rebuild(doc)
    assert solve(doc).namespace["distance@Measurement 1"][1] == pytest.approx(12)


def test_the_whole_part_and_an_edge() -> None:
    doc, _ext = plate()
    whole = doc.new_feature_id()
    doc.features.append(Feature(whole, "measurement", "Measurement 1"))
    res = rebuild(doc)[whole]
    assert res.extras["volume"] == pytest.approx(25000)
    assert solve(doc).namespace["volume@Measurement 1"][1] == pytest.approx(25000)
    assert solve(doc).namespace["angle@Measurement 1"][1] == 0  # not measured: 0


def test_saved_measurements_of_spline_circles_keep_their_values() -> None:
    """The Measure window reads a circle stored as a spline (the round ends of a sweep). A
    saved measurement must not: formulas read it, and a part made with 1.0.0 would change
    shape. Two such ends gave ``distance``, one gave no ``diameter``."""
    from OCP.TopAbs import TopAbs_EDGE

    from fdcad.core.io import fdef
    from fdcad.core.measure import measure
    from fdcad.samples.make import SAMPLE_DIR
    from tests.core.test_measure import _all

    doc = fdef.load(SAMPLE_DIR / "swept_spring.fdprt")
    b = body(rebuild(doc), doc.features[-1].id)
    ends = [e for e in _all(b.shape, TopAbs_EDGE) if measure([e]).get("diameter") is not None]
    assert len(ends) >= 2
    for name, picked in (("One", ends[:1]), ("Two", [ends[0], ends[-1]])):
        doc.features.append(
            Feature(
                doc.new_feature_id(),
                "measurement",
                name,
                refs={"items": [reference_for(b, e) for e in picked]},
            )
        )
    res = rebuild(doc)
    one, two = (res[f.id] for f in doc.features[-2:])
    assert "length" in one.extras and "diameter" not in one.extras
    assert two.extras["distance"] > 0
