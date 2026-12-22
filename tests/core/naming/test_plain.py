"""Topological names in messages are put into words (D2941)."""

from __future__ import annotations

import pytest

from fdcad.core.document.model import Document, Feature, new_document
from fdcad.core.naming.plain import plain_text


@pytest.fixture
def doc() -> Document:
    made = new_document()
    for fid, kind, name in (
        ("f6", "extrude", "Extrude 1"),
        ("f8", "extrude", "Cut 1"),
        ("f9", "fillet", "Rim Round"),
    ):
        made.features.append(Feature(fid, kind, name))
    return made


@pytest.mark.parametrize(
    ("raw", "plain"),
    [
        (
            "Chamfer 1: edge edge(f6/side/e10|f8/side/e3#2) is far from where it was picked.",
            "Chamfer 1: edge of Extrude 1 and Cut 1 is far from where it was picked.",
        ),
        (
            "Shell 1 failed: face f9/fillet/edge(f6/face#1|f6/side/e10) and 2 more bends",
            "Shell 1 failed: face of Rim Round and 2 more bends",
        ),
        (
            "From face f99/cap/end was lost",
            "From face of a feature that is not in the part was lost",
        ),
        (
            "Shell 1: missing reference f6/cap/end. Reselect the face.",
            "Shell 1: missing reference to a face of Extrude 1. Reselect the face.",
        ),
        ("faces f6/cap/end, f6/side/e3 and f8/side/e1.", "faces of Extrude 1 and Cut 1."),
        ("(f6/cap/end)", "(a face of Extrude 1)"),
        (
            "Lost: vertex(f6/cap/end|f6/side/e3|f8/side/e1#2)",
            "Lost: a vertex of Extrude 1 and Cut 1",
        ),
        ("the edge (rim) is 5 mm/s, see f6", "the edge (rim) is 5 mm/s, see f6"),
        ("edge(s) selected", "edge(s) selected"),
    ],
)
def test_names_become_words(doc: Document, raw: str, plain: str) -> None:
    assert plain_text(raw, doc) == plain
