"""A thread on a hole or shaft it cannot hold on says so, and the size that a round edge
picks is one that works (D3000)."""

from typing import Any

import pytest

from fdcad.core.document.model import Document, Param, new_document
from fdcad.core.features.base import FeatureState
from fdcad.core.features.preview import build_preview
from fdcad.core.features.thread_fit import fit_note, fitting_size, thread_height
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.sketch.model import Circle, Sketch
from tests.core.features.test_cosmetic_thread import add_thread, end_edge_ref, shaft
from tests.core.features.test_features import add_extrude, add_sketch, messages
from tests.core.features.test_modeled_thread import add_modeled


def ring(hole: float, length: float = 12.0) -> tuple[Document, str, str]:
    """A round block with a plain hole ``hole`` mm wide, and the hole's edge."""
    doc = new_document()
    s = Sketch()
    c = s.add_point(0, 0)
    out = s.new_id()
    s.entities[out] = Circle(out, c, hole)
    bore = s.new_id()
    s.entities[bore] = Circle(bore, c, hole / 2)
    ext = add_extrude(doc, add_sketch(doc, s, {"feature": "f2"}), length)
    return doc, ext, bore


@pytest.mark.parametrize(
    ("wide", "internal", "inch", "size"),
    [
        (12.0, True, False, "M14"),  # the M14 tap drill, not the M12 thread itself
        (5.0, True, False, "M6"),
        (10.5, True, False, "M12x1.5"),  # nearer than the 10.25 of M12
        (8.0, True, False, "M8"),  # no metric tap drill: what it was drawn for
        (12.0, False, False, "M12"),
        (6.0, False, False, "M6"),
        (6.35, False, False, "1/4-20"),
        (7.9375, False, True, "5/16-18"),  # an inch part: not M8
        (7.9375, False, False, "M8"),
        (5.105, True, True, "1/4-20"),
        (70.0, True, False, None),
        (5.5, True, False, "M6x0.75"),  # M5 clearance: a metric part gets no 1/4-32 (D2995)
        (6.6, True, False, "M8"),  # M6 clearance: no 5/16-18
        (5.558, True, False, "1/4-32"),  # the inch drill itself, in a part in mm
        (6.8, True, True, "5/16-24"),
    ],
)
def test_the_size_that_fits_a_round_edge(
    wide: float, internal: bool, inch: bool, size: str | None
) -> None:
    assert fitting_size(wide, internal, inch) == size


def test_a_note_only_when_the_thread_does_not_hold() -> None:
    assert fit_note(12.0, 12.0, 1.75, True) and not fit_note(10.25, 12.0, 1.75, True)
    assert not fit_note(12.0, 12.0, 1.75, False) and fit_note(10.0, 12.0, 1.75, False)
    assert fit_note(10.3, 12.0, 1.75, True, "extrude")
    assert not fit_note(12.0, 12.0, 1.75, True, "extrude")
    assert fit_note(11.9, 12.0, 1.75, False, "extrude")
    assert not fit_note(10.1, 12.0, 1.75, False, "extrude")
    assert not fit_note(12.0, 12.0, 1.75, True, form="sketch")  # its height is not known
    assert thread_height("printable", 2.0) == 0.625 and thread_height("acme", 2.0) == 1.0
    # The size's name only while the diameter is still the size's own.
    assert "M12 thread" in fit_note(12.0, 12.0, 1.75, True, size="M12")
    assert "13 mm thread" in fit_note(13.0, 13.0, 1.75, True, size="M12")


def test_a_cut_thread_in_a_hole_of_its_own_size_warns() -> None:
    """The part looked threaded, but 0.2 mm deep, and nothing said so."""
    doc, ext, eid = ring(12.0)
    values: dict[str, Any] = {
        "size": "M12",
        "diameter": Param("12", 12.0),
        "pitch": Param("1.75", 1.75),
        "length": Param("5", 5.0),
    }
    fid = add_modeled(doc, end_edge_ref(doc, ext, eid), **values)
    results = rebuild(doc)
    assert results[fid].state is FeatureState.WARNING
    said = messages(results[fid])
    assert "12 mm wide, too wide for the M12 thread, so almost nothing is cut" in said
    assert "Make the hole 10.25 mm, choose a larger size, or choose Extrude Thread." in said
    # The panel says it before OK.
    assert build_preview(doc, doc.feature(fid), results).warning in said
    doc.feature(fid).params.update(
        {"size": "M14", "diameter": Param("14", 14.0), "pitch": Param("2", 2.0)}
    )
    results = rebuild(doc)
    assert results[fid].state is FeatureState.OK, messages(results[fid])
    assert build_preview(doc, doc.feature(fid), results).warning == ""


def test_a_thread_on_a_shaft_that_is_too_thin_warns() -> None:
    doc, ext, eid = shaft(radius=5.0)
    values = {"diameter": Param("12", 12.0), "pitch": Param("1.75", 1.75), "size": "M12"}
    cut = add_modeled(doc, end_edge_ref(doc, ext, eid), length=Param("5", 5.0), **values)
    said = messages(rebuild(doc)[cut])
    assert "the shaft is 10 mm across, too thin for the M12 thread" in said
    assert "Make the shaft 12 mm" in said


def test_a_cosmetic_thread_warns_too() -> None:
    doc, ext, eid = ring(10.0)
    fid = add_thread(doc, end_edge_ref(doc, ext, eid))
    result = rebuild(doc)[fid]
    assert result.state is FeatureState.WARNING and len(result.threads) == 1
    assert messages(result).endswith(
        "the hole is 10 mm wide, too wide for the M10 thread. Make the hole 8.5 mm, or choose "
        "a larger size."
    )
