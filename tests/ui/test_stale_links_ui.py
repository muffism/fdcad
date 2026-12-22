"""A bar above the view says that a sketch no longer follows the part (user test finding 9,
D2945)."""

from __future__ import annotations

from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Document
from fdcad.core.sketch.links import source_data
from fdcad.core.sketch.model import Sketch, sketch_from_data
from fdcad.core.sketch.projection import project_model
from fdcad.ui import strings
from fdcad.ui.main_window import stale_links
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.session import DocumentSession
from tests.core.features.test_features import add_sketch
from tests.core.sketch.test_model_links import TOP_FACE, _plate_with_hole
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def _linked(count: int) -> tuple[Document, list[str]]:
    """A plate with a hole, and sketches on top that copy the hole's centre."""
    doc: Any
    doc, ext, body = _plate_with_hole()
    centre = project_model(body, TOP_FACE).circles[0]
    assert centre.source is not None
    out = []
    for _ in range(count):
        s = Sketch()
        copy = s.add_point(20, 15, True)
        s.entities[copy].source = source_data(centre.source)  # type: ignore[union-attr]
        s.relate("fixed", copy)
        out.append(add_sketch(doc, s, {"kind": "face", "name": f"{ext}/cap/end"}))
    return doc, out


def _show(qtbot: QtBot, window: MainWindow, doc: Document) -> DocumentTab:
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        tab = window.add_session(session)
    return tab


@pytest.mark.parametrize("count", [1, 2])
def test_the_bar_names_the_sketch_and_updates_it(
    qtbot: QtBot, window: MainWindow, count: int
) -> None:
    doc, sketches = _linked(count)
    tab = _show(qtbot, window, doc)
    assert stale_links.KEY not in tab.message_bars.bars
    doc.features[4].data["entities"][-2]["x"] = 25.0  # the hole moves 5 mm
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        tab.session.request_rebuild()
    bar = tab.message_bars.bars[stale_links.KEY]
    assert bar.level == "warning"
    for fid in sketches:
        assert doc.feature(fid).name in bar.label.text()
    assert sketch_from_data(doc.feature(sketches[0]).data).xy("e1") == (20.0, 15.0)  # D250

    assert bar.action_button is not None
    assert bar.action_button.text() == strings.STALE_LINKS_UPDATE
    before = tab.session.undo.index()
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        bar.action_button.click()
    for fid in sketches:
        assert sketch_from_data(doc.feature(fid).data).xy("e1") == pytest.approx((25.0, 15.0))
    qtbot.waitUntil(lambda: stale_links.KEY not in tab.message_bars.bars)
    assert tab.session.undo.index() == before + 1  # one undo step for all of them
