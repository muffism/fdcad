"""A sketch text whose font is not there (DECISIONS D3022)."""

from __future__ import annotations

import pytest

from fdcad.core.document.model import new_document
from fdcad.core.features.base import FeatureState
from fdcad.core.rebuild.engine import RebuildEngine
from fdcad.core.sketch import text as sketch_text
from fdcad.core.sketch.model import Sketch
from fdcad.core.sketch.text import SketchText, replaced_font, replaced_fonts
from tests.core.features.test_features import add_sketch

MISSING = "No Such Font 123"
FRONT = {"feature": "f2"}


def test_a_font_that_is_not_there_names_the_one_drawn() -> None:
    assert replaced_font(MISSING)
    assert replaced_fonts([SketchText("t1", "A", font=MISSING), SketchText("t2", "B")]) == {
        MISSING: replaced_font(MISSING)
    }


def test_names_of_the_same_font_are_not_reported() -> None:
    drawn = replaced_font(MISSING)  # a font every test computer has
    for name in ("", "sans-serif", "Sans Serif", drawn, drawn.upper(), drawn.lower()):
        assert replaced_font(name) == ""
    for spelling in (drawn.replace(" ", ""), f"{drawn} Regular", f"{drawn}-Regular", f"{drawn}MT"):
        assert replaced_font(spelling) == ""
    for mapped in ("serif", "monospace", "courier"):  # names the kernel maps on purpose
        assert replaced_font(mapped) == ""


def test_the_sketch_warns_and_keeps_its_shape() -> None:
    doc = new_document()
    add_sketch(doc, Sketch(texts=[SketchText("t1", "AB", font=MISSING)]), FRONT)
    result = list(RebuildEngine().rebuild(doc).results.values())[-1]
    assert result.state is FeatureState.WARNING
    (issue,) = result.issues
    assert MISSING in issue.message and replaced_font(MISSING) in issue.message
    assert result.sketch is not None and result.sketch.profile is not None


def test_the_text_is_built_again_once_the_font_is_there(monkeypatch: pytest.MonkeyPatch) -> None:
    doc = new_document()
    add_sketch(doc, Sketch(texts=[SketchText("t1", "AB", font=MISSING)]), FRONT)
    engine = RebuildEngine()
    engine.rebuild(doc)
    monkeypatch.setattr(sketch_text, "replaced_font", lambda _name: "")
    result = list(engine.rebuild(doc).results.values())[-1]
    assert result.state is FeatureState.OK
