"""Edges that round on their own but not together are named as such (D2604).

Found by the edit storm on the gearbox: at a draft of 3.03 degrees (3 as built) the
kernel could not round the four boss roots in one call, though each rounded alone.
The fillet named the fourth edge and said the radius was too large for it, which
was not so: it rounds alone. The edges of each wall meet at a corner, so rounding
them in passes would change that corner; the fix buttons (D1405) offer it instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from fdcad.core.document.model import Param
from fdcad.core.features import fillet
from fdcad.core.features.base import FeatureState
from fdcad.core.io import fdef
from fdcad.core.naming.names import NamedShape
from fdcad.core.naming.select import reference_for
from fdcad.core.rebuild.engine import RebuildEngine
from fdcad.core.rebuild.runner import rebuild
from tests.core.features.test_features import body, messages, plate
from tests.core.features.test_fillet import add_fillet, top_edges


@pytest.fixture
def one_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """The kernel, as on the gearbox: two edges in one call on the first body fail."""
    real = fillet.round_edges
    first: list[NamedShape] = []

    def flaky(fid: str, b: NamedShape, items: list[Any], *rest: Any) -> NamedShape | None:
        if not first:
            first.append(b)
        if b is first[0] and len(items) > 1:
            return None
        return real(fid, b, items, *rest)

    monkeypatch.setattr(fillet, "round_edges", flaky)


@pytest.mark.usefixtures("one_at_a_time")
def test_an_edge_that_rounds_alone_is_not_blamed_on_its_radius() -> None:
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    refs = [reference_for(b, e) for e in top_edges(b, ext)[:2]]
    fid = add_fillet(doc, 2.0, edges=refs)
    res = rebuild(doc)[fid]
    assert res.state is FeatureState.ERROR
    text = messages(res)
    assert "failed on 1 of 2 edges: edge 2 (rounds on its own)" in text
    assert "cannot round them together" in text
    assert "radius is larger" not in text


def test_a_radius_too_large_still_says_so() -> None:
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    refs = [reference_for(b, e) for e in top_edges(b, ext)[:2]]
    fid = add_fillet(doc, 12.0, edges=refs)  # more than the 10 mm plate allows
    text = messages(rebuild(doc)[fid])
    assert "radius is larger" in text and "rounds on its own" not in text


def _corner_edges(b: NamedShape) -> list[Any]:
    """The four upright edges of the 50 by 50 plate, in order round the plate."""
    from fdcad.core.features.fillet_tangent import middle
    from fdcad.core.features.modify import edges_of

    out: list[Any] = []
    for _n, face in b.faces:
        for edge in edges_of(face):
            if abs(middle(edge).Z() - 5) < 1e-6 and not any(edge.IsSame(o) for o in out):
                out.append(edge)
    return out


@pytest.mark.parametrize("radius", [25.0, 30.0])
def test_four_equal_edges_whose_rounds_meet_report_evenly(radius: float) -> None:
    """Audit E item 8 (D2680): at 25 mm the rounds of the plate's four corners meet.
    Only the second and fourth were named, "rounds on its own", with no largest
    radius and no Reduce fix; now all four are named alike with the radius."""
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    refs = [reference_for(b, e) for e in _corner_edges(b)]
    fid = add_fillet(doc, radius, edges=refs)
    res = rebuild(doc)[fid]
    assert res.state is FeatureState.ERROR
    text = messages(res)
    assert "failed on 4 of 4 edges" in text, text
    words = [f"edge {k} (largest radius 24.4 mm)" for k in range(1, 5)]
    assert all(w in text for w in words), text
    assert "run into each other" in text and "rounds on its own" not in text
    labels = [f.label for i in res.issues for f in i.fixes]
    assert "Reduce the radius to 24.4 mm" in labels, labels
    assert "Fillet the rest (skip 2 edges)" in labels  # two corners still round together
    fixed = add_fillet(doc, 24.4, edges=refs)
    doc.features = [f for f in doc.features if f.id != fid]
    assert rebuild(doc)[fixed].state is FeatureState.OK  # the offered radius builds


@pytest.mark.slow
def test_the_gearbox_boss_roots_at_a_slightly_larger_draft() -> None:
    doc = fdef.load(Path(__file__).parents[3] / "samples" / "gearbox.fdprt")
    doc.solid = {}
    boss = next(f for f in doc.features if f.name == "Output Bearing Boss")
    boss.params["draft_angle"] = Param("3.03", boss.params["draft_angle"].value * 1.01)
    roots = next(f for f in doc.features if f.name == "Boss Roots")
    result = RebuildEngine().rebuild(doc).results[roots.id]
    issue = next(i for i in result.issues if i.state is FeatureState.ERROR)
    # Edges 3 and 4, the roots of the two mirrored bosses, fail as a pair from about
    # 1.86 mm up at this draft, so both are named with that radius (D2680); the fix that
    # keeps the radius is still offered.
    assert "edge 3 (largest radius 1.82 mm), edge 4 (largest radius 1.82 mm)" in issue.message
    labels = [f.label for f in issue.fixes]
    assert "Fillet each chain as its own feature (2 fillets)" in labels, labels
    assert "Reduce the radius to 1.82 mm" in labels


def test_enclosure_corners_have_no_common_radius_above_a_sixteenth() -> None:
    doc = fdef.load(Path(__file__).parents[3] / "samples" / "enclosure.fdprt")
    corner = next(f for f in doc.features if f.type == "fillet")
    corner.params["radius"] = Param("500", 500.0)
    issue = rebuild(doc)[corner.id].issues[0]
    assert "failed on 4 of 4 edges" in issue.message
    assert not any(f.action == "set_param" for f in issue.fixes)
    assert "57.4" not in issue.message
    assert "Edit the fillet" in issue.message


@pytest.mark.parametrize("meeting", [False, True])
def test_recheck_the_rounded_radius_even_when_the_raw_limit_built(
    monkeypatch: pytest.MonkeyPatch, meeting: bool
) -> None:
    from fdcad.core.features.fixes import fixed_feature

    doc, ext = plate()
    b = body(rebuild(doc), ext)
    edges = _corner_edges(b) if meeting else top_edges(b, ext)[:1]
    fid = add_fillet(doc, 30.0 if meeting else 12.0, edges=[reference_for(b, e) for e in edges])
    original = rebuild(doc)[fid].issues[0]
    rejected = next(f.data["value"] for f in original.fixes if f.action == "set_param")
    real = fillet.round_edges
    tried = []

    def refuse_rounded(fid: str, b: NamedShape, items: list[Any], law: Any) -> NamedShape | None:
        if len(items) == len(edges) and law(items[0])[0][1] == rejected:
            tried.append(rejected)
            return None
        return real(fid, b, items, law)

    monkeypatch.setattr(fillet, "round_edges", refuse_rounded)
    issue = rebuild(doc)[fid].issues[0]
    assert tried
    for fix in issue.fixes:
        if fix.action == "set_param":
            assert fix.data["value"] != rejected
            fixed = fixed_feature(doc, fid, fix)
            assert fixed is not None
            doc.features[-1] = fixed
            assert rebuild(doc)[fid].state is FeatureState.OK
            return
    assert "Edit the fillet" in issue.message


def test_no_unchecked_reduction_after_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    fid = add_fillet(doc, 12.0, edges=[reference_for(b, top_edges(b, ext)[0])])
    monkeypatch.setattr(fillet, "EXTRAS_SECONDS", 0.0)
    issue = rebuild(doc)[fid].issues[0]
    assert not any(f.action == "set_param" for f in issue.fixes)
    assert "Edit the fillet" in issue.message


def test_a_reduction_must_also_preserve_edges_to_keep() -> None:
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    ref = reference_for(b, top_edges(b, ext)[0])
    fid = add_fillet(doc, 12.0, edges=[ref], keep_edges=[ref])
    issue = rebuild(doc)[fid].issues[0]
    assert not any(f.action == "set_param" for f in issue.fixes)


def test_reduction_matches_the_value_entered_in_inches() -> None:
    from fdcad.core.features.fixes import fixed_feature
    from fdcad.core.units import UnitSystem

    doc, ext = plate()
    b = body(rebuild(doc), ext)
    fid = add_fillet(doc, 12.0, edges=[reference_for(b, top_edges(b, ext)[0])])
    doc.units = UnitSystem.IN
    doc.feature(ext).params["depth"] = Param("10 mm", 10.0)
    doc.feature(fid).params["radius"] = Param("12 mm", 12.0)
    issue = rebuild(doc)[fid].issues[0]
    reduce = next(f for f in issue.fixes if f.action == "set_param")
    fixed = fixed_feature(doc, fid, reduce)
    assert fixed is not None
    radius = fixed.params["radius"]
    assert isinstance(radius, Param) and float(radius.expr) * 25.4 == reduce.data["value"]
    doc.features[-1] = fixed
    assert rebuild(doc)[fid].state is FeatureState.OK


def test_timeout_during_the_first_combined_trial_stops_the_search(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    doc, ext = plate()
    b = body(rebuild(doc), ext)
    refs = [reference_for(b, e) for e in _corner_edges(b)]
    fid = add_fillet(doc, 60.0, edges=refs)
    real = fillet.round_edges
    trials: list[float] = []
    monkeypatch.setattr(
        fillet, "time", SimpleNamespace(perf_counter=lambda: 5.0 if trials else 0.0)
    )

    def counted(fid: str, b: NamedShape, items: list[Any], law: Any) -> NamedShape | None:
        radius = law(items[0])[0][1]
        if len(items) == 4 and radius < 60.0:
            trials.append(radius)
        return real(fid, b, items, law)

    monkeypatch.setattr(fillet, "round_edges", counted)
    issue = rebuild(doc)[fid].issues[0]
    assert len(trials) == 1
    assert not any(f.action == "set_param" for f in issue.fixes)


@pytest.mark.usefixtures("one_at_a_time")
def test_trying_edges_together_stops_at_its_time_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Adding edges back one at a time rebuilt the growing set per edge: a whole
    feature of the living hinge sample (360 edges) took 230 s to fail (D2905). After
    ``TOGETHER_SECONDS`` the rest are named as not checked, not as failing."""
    monkeypatch.setattr(fillet, "TOGETHER_SECONDS", 0.0)
    doc, ext = plate()
    b = body(rebuild(doc), ext)
    refs = [reference_for(b, e) for e in top_edges(b, ext)[:3]]
    fid = add_fillet(doc, 2.0, edges=refs)
    res = rebuild(doc)[fid]
    assert res.state is FeatureState.ERROR
    text = messages(res)
    assert "failed on 0 of 3 edges, and 3 were not checked" in text
    assert "edge 1 (not checked)" in text and "may round" in text
    assert "radius is larger" not in text


def test_a_long_list_of_edges_is_cut_short() -> None:
    names = [f"edge {n}" for n in range(1, 31)]
    assert fillet.listed(names[: fillet.LISTED_EDGES]) == ", ".join(names[: fillet.LISTED_EDGES])
    text = fillet.listed(names)
    assert text.startswith("edge 1, edge 2,") and text.endswith("edge 10 and 20 more")
