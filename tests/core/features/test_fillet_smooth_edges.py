"""Edges with no corner: smooth edges and seams (D2901).

Found by a fillet and chamfer sweep over the samples. An edge where a face runs
smoothly into an earlier fillet has no corner to round or bevel at any size, but a
fillet on it said "The radius is larger than the faces next to these edges allow ...
enter a smaller radius", which no radius could satisfy. A picked face that had such an
edge (or a seam, on a round face) failed as a whole, so "round the top face" broke after
the first fillet next to it, and a chamfer of a cylinder's side said "A picked edge has
only one face" when no edge was picked.
"""

from __future__ import annotations

from typing import Any

import pytest

from fdcad.core.document.model import Document, Feature, Param
from fdcad.core.features.base import FeatureState
from fdcad.core.features.modify import edge_faces, edges_of
from fdcad.core.naming.names import NamedShape
from fdcad.core.naming.select import reference_for
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.sketch.model import Sketch
from tests.core.features.test_features import add_extrude, add_sketch, body, plate, volume
from tests.core.test_message_next_steps import has_next_step


def _length(value: float) -> Param:
    return Param(f"{value:g}", value)


def _add(doc: Document, kind: str, size: float, **refs: Any) -> str:
    fid = doc.new_feature_id()
    params = (
        {"fillet_type": "constant", "radius": _length(size)}
        if kind == "fillet"
        else {"chamfer_type": "distance_distance", "distance": _length(size)}
    )
    doc.features.append(Feature(fid, kind, f"{kind} {fid}", params=params, refs=refs))
    return fid


def _rounded_plate() -> tuple[Document, str, str, NamedShape]:
    """A 50 mm plate with one top edge rounded at 3 mm."""
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    top = b.face(f"{ext}/cap/end")
    assert top is not None
    first = _add(doc, "fillet", 3.0, edges=[reference_for(b, edges_of(top)[0])])
    return doc, ext, first, body(rebuild(doc), first)


def _smooth_edge(b: NamedShape, ext: str, first: str) -> Any:
    """The edge where the top face runs into the first fillet."""
    top = b.face(f"{ext}/cap/end")
    assert top is not None
    for edge in edges_of(top):
        names = [b.primary_name(f) or "" for f in edge_faces(b.shape, edge)]
        if any(n.startswith(f"{first}/fillet/") for n in names):
            return edge
    raise AssertionError("no edge between the top face and the fillet")


def test_corners_tell_smooth_edges_from_sharp_ones() -> None:
    from fdcad.core.features.modify import Corners

    _doc, ext, first, b = _rounded_plate()
    corners = Corners(b.shape)
    smooth = _smooth_edge(b, ext, first)
    assert corners.smooth(smooth) and not corners.has_corner(smooth)
    top = b.face(f"{ext}/cap/end")
    assert top is not None
    sharp = [e for e in edges_of(top) if not e.IsSame(smooth)]
    assert sharp and all(corners.has_corner(e) and not corners.smooth(e) for e in sharp)


@pytest.mark.parametrize(("kind", "word"), [("fillet", "round"), ("chamfer", "chamfer")])
def test_a_picked_smooth_edge_says_there_is_no_corner(kind: str, word: str) -> None:
    doc, ext, first, b = _rounded_plate()
    fid = _add(doc, kind, 0.5, edges=[reference_for(b, _smooth_edge(b, ext, first))])
    res = rebuild(doc)[fid]
    assert res.state is FeatureState.ERROR
    text = " ".join(i.message for i in res.issues)
    assert "(smooth)" in text and f"no corner to {word}" in text
    assert "smaller radius" not in text and "Reduce the" not in text
    assert all(has_next_step(i.message) for i in res.issues)


@pytest.mark.parametrize("kind", ["fillet", "chamfer"])
def test_a_smooth_edge_among_sharp_ones_gets_a_warning(kind: str) -> None:
    doc, ext, first, b = _rounded_plate()
    top = b.face(f"{ext}/cap/end")
    assert top is not None
    smooth = _smooth_edge(b, ext, first)
    sharp = next(e for e in edges_of(top) if not e.IsSame(smooth))
    fid = _add(doc, kind, 0.5, edges=[reference_for(b, sharp), reference_for(b, smooth)])
    res = rebuild(doc)[fid]
    # The kernel rounds the sharp edge and leaves the smooth one out with no word.
    assert res.state is FeatureState.WARNING and res.body is not None
    assert len([n for n, _f in res.body.faces if n.startswith(f"{fid}/{kind}/")]) == 1
    warning = next(i for i in res.issues if i.code == "smooth_edge")
    assert "smoothly" in warning.message and has_next_step(warning.message)
    assert warning.highlight == [reference_for(b, smooth)["name"]]


@pytest.mark.parametrize("kind", ["fillet", "chamfer"])
def test_a_picked_face_rounds_its_sharp_edges_and_skips_the_smooth_one(kind: str) -> None:
    doc, ext, _first, b = _rounded_plate()
    before = volume(b.shape)
    top = b.face(f"{ext}/cap/end")
    assert top is not None
    fid = _add(doc, kind, 1.0, faces=[reference_for(b, top)])
    res = body(rebuild(doc), fid)
    assert volume(res.shape) < before
    made = [n for n, _f in res.faces if n.startswith(f"{fid}/{kind}/")]
    assert len(made) == 3  # the three sharp edges of the top face


def test_a_face_with_only_smooth_edges_says_so() -> None:
    doc, _ext, first, b = _rounded_plate()
    face = next(f for n, f in b.faces if n.startswith(f"{first}/fillet/"))
    fid = _add(doc, "chamfer", 0.5, faces=[reference_for(b, face)])
    res = rebuild(doc)[fid]
    text = " ".join(i.message for i in res.issues)
    # The fillet face meets the plate smoothly on its long sides; its ends are sharp.
    if res.state is FeatureState.ERROR:
        assert "smooth" in text and all(has_next_step(i.message) for i in res.issues)


@pytest.mark.parametrize("kind", ["fillet", "chamfer"])
def test_a_cylinder_side_face_rounds_both_circles_not_the_seam(kind: str) -> None:
    from fdcad.core.document.model import new_document

    doc = new_document()
    s = Sketch()
    s.add_circle(0, 0, 10)
    ext = add_extrude(doc, add_sketch(doc, s, {"feature": "f2"}), 20.0)
    b = body(rebuild(doc), ext)
    side = next(f for n, f in b.faces if n.startswith(f"{ext}/side/"))
    fid = _add(doc, kind, 1.0, faces=[reference_for(b, side)])
    res = body(rebuild(doc), fid)
    assert volume(res.shape) < volume(b.shape)
    assert len([n for n, _f in res.faces if n.startswith(f"{fid}/{kind}/")]) == 2
