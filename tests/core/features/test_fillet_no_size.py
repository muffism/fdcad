"""An edge the kernel cannot round at any size says so (D2906).

Found by the fillet and chamfer sweep: on piped_frame, a fillet on a mitre edge where
two tubes meet at a right angle failed at every radius from 0.3 to 20 mm, and the
search for a largest radius found nothing down to a sixteenth. The message still said
the radius was larger than the faces allow and to enter a smaller one, which could not
help. A chamfer of the same edge builds.
"""

from __future__ import annotations

from pathlib import Path

from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer

from fdcad.core.document.model import Feature, Param
from fdcad.core.features.base import FeatureState
from fdcad.core.io.fdef import load
from fdcad.core.naming.select import reference_for
from fdcad.core.rebuild.engine import RebuildEngine
from tests.core.test_message_next_steps import has_next_step

SAMPLE = Path(__file__).resolve().parents[3] / "samples" / "piped_frame.fdprt"
MITRE = "edge(f6/pipe/outer|f6/pipe/outer#4)"


def test_a_mitre_edge_no_radius_rounds_says_to_chamfer() -> None:
    doc = load(SAMPLE)
    engine = RebuildEngine()
    report = engine.rebuild(doc)
    b = next(
        report.results[f.id].body
        for f in reversed(doc.features)
        if report.results[f.id].body is not None
    )
    ex = TopExp_Explorer(b.shape, TopAbs_EDGE)
    ref = None
    while ex.More() and ref is None:
        found = reference_for(b, ex.Current())
        if found is not None and found.get("name") == MITRE:
            ref = found
        ex.Next()
    assert ref is not None
    results = {}
    for kind, params in (
        ("fillet", {"fillet_type": "constant", "radius": Param("1", 1.0)}),
        ("chamfer", {"chamfer_type": "distance_distance", "distance": Param("1", 1.0)}),
    ):
        fid = doc.new_feature_id()
        doc.features.append(Feature(fid, kind, kind, params=params, refs={"edges": [ref]}))
        results[kind] = engine.rebuild(doc).results[fid]
        doc.features.pop()
    fillet = results["fillet"]
    assert fillet.state is FeatureState.ERROR
    text = " ".join(i.message for i in fillet.issues)
    assert "(no size works)" in text and "a smaller radius will not help" in text
    assert "Use a chamfer on these edges" in text and "enter a smaller radius" not in text
    assert all(has_next_step(i.message) for i in fillet.issues)
    assert results["chamfer"].state is FeatureState.OK  # the suggestion builds
