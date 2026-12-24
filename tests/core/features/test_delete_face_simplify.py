"""Delete Face fills small holes by size (TR388, D990)."""

from __future__ import annotations

import pytest

from fdcad.core.document.model import Param
from fdcad.core.features import delete_face
from fdcad.core.features.base import REGISTRY, FeatureState
from fdcad.core.features.preview import build_preview
from fdcad.core.rebuild import remote
from fdcad.core.rebuild.engine import RebuildEngine
from tests.core.features.phase3_parts import (
    add_feature,
    block_with_hole_and_boss,
    ok_body,
    rebuild,
    volume_of,
)


def test_holes_up_to_a_size_are_filled_without_picks() -> None:
    doc, _ids = block_with_hole_and_boss()
    before = volume_of(ok_body(rebuild(doc), doc.features[-1].id).shape)
    fid = add_feature(doc, "delete_face", {"option": "patch", "hole_size": Param("12", 12.0)}, {})
    body = ok_body(rebuild(doc), fid)
    assert volume_of(body.shape) == pytest.approx(before + 3.14159265 * 25 * 10, rel=1e-6)


def test_no_hole_small_enough_says_so() -> None:
    doc, _ids = block_with_hole_and_boss()
    fid = add_feature(doc, "delete_face", {"option": "patch", "hole_size": Param("2", 2.0)}, {})
    result = rebuild(doc)[fid]
    assert result.state is FeatureState.ERROR
    assert "enter a larger hole size" in result.issues[0].message


def test_a_hole_size_that_takes_minutes_has_no_preview_and_builds_elsewhere(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D3049: one kernel call filled 300 holes. It held the window for more than 18
    minutes, first for the preview and again after OK, and could not be stopped."""
    doc, _ids = block_with_hole_and_boss()
    engine = RebuildEngine()
    body = engine.rebuild(doc).body
    assert body is not None
    values = {"option": "patch", "hole_size": Param("12", 12.0)}
    fid = add_feature(doc, "delete_face", values, {})
    results = engine.rebuild(doc).results
    feature, kind = doc.feature(fid), REGISTRY["delete_face"]
    assert build_preview(doc, feature, results).error is None
    assert kind.expected_seconds(feature, body) == 0.0  # one hole is quick

    monkeypatch.setattr(delete_face, "HOLE_FACE_SECONDS", 10.0)  # as if there were many
    seconds = kind.expected_seconds(feature, body)
    assert seconds == 10.0 * len(body.faces)
    shown = build_preview(doc, feature, results)
    assert shown.shape is None and "1 holes can take minutes" in str(shown.error)
    assert "Press OK" in str(shown.error)
    # OK builds it in the helper process, so the window stays live and Cancel works.
    engine = RebuildEngine()
    assert remote.estimate(engine, doc, {}, body) == seconds > remote.REMOTE_SECONDS
    ok_body(rebuild(doc), fid)
