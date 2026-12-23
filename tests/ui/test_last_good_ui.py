"""The part stays in sight when nothing of it builds any more (D2975)."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Document, Param, new_document
from fdcad.core.graph.model import Graph, Node, Wire
from fdcad.ui.main_window import last_good
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.node_editor.install import panel_of
from fdcad.ui.node_editor.panel import NodeEditorPanel
from fdcad.ui.session import DocumentSession
from tests.core.graph.test_rebuild import _plate, add_variables
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def _show(qtbot: QtBot, window: MainWindow, doc: Document) -> DocumentTab:
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        tab = window.add_session(session)
    return tab


def _layer(tab: DocumentTab) -> list[object]:
    return list(getattr(tab.viewport, "print_layers", {}).get(last_good.LAYER, []))


def test_set_variable_above_its_graph_keeps_the_part_and_says_what_to_do(
    qtbot: QtBot, window: MainWindow
) -> None:
    """The whole part vanished, and "Move Graph 1 above Extrude 1" did not say how."""
    doc = new_document()
    add_variables(doc, Depth=("10mm", 10.0))
    _sid, plate = _plate(doc, "=Depth")
    tab = _show(qtbot, window, doc)
    panel: NodeEditorPanel = panel_of(window)
    panel.bind(tab.session)
    assert not _layer(tab)

    def drive(g: Graph) -> None:
        value = {"kind": "length", "value": Param("25", 25.0)}
        g.nodes += [Node("n1", "value", value), Node("n2", "set_variable", {"variable": "Depth"})]
        g.wires.append(Wire("n1", "out", "n2", "value"))
        g.next_node = 3

    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.edit(drive, "Set Variable")
    assert tab.session.report is not None and tab.session.report.body is None
    assert len(_layer(tab)) == 1
    said = tab.message_bars.bars[last_good.KEY].label.text()
    assert "select Right Plane" in said and "Set Graph Position" in said and "faint shape" in said
    assert window.tree is not None
    window.tree.select(doc.features[3].id)
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        assert panel.set_position()
    assert window.status.text() == "Graph 1 now runs after Right Plane."
    assert tab.session.report.results[plate].body is not None
    assert not _layer(tab) and last_good.KEY not in tab.message_bars.bars


def test_an_emptied_part_shows_nothing_faint(qtbot: QtBot, window: MainWindow) -> None:
    doc = new_document()
    _sid, plate = _plate(doc)
    tab = _show(qtbot, window, doc)
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        doc.feature(plate).suppressed = True
        tab.session.request_rebuild()
    assert not _layer(tab) and last_good.KEY not in tab.message_bars.bars


@pytest.mark.parametrize("fixed", [True, False])
def test_a_failed_first_solid_shows_the_part_before_it(
    qtbot: QtBot, window: MainWindow, fixed: bool
) -> None:
    doc = new_document()
    sid, plate = _plate(doc)
    tab = _show(qtbot, window, doc)
    entities = doc.feature(sid).data["entities"]
    doc.feature(sid).data["entities"] = []
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        tab.session.request_rebuild()
    assert len(_layer(tab)) == 1
    if fixed:
        doc.feature(sid).data["entities"] = entities
    else:
        doc.features = [f for f in doc.features if f.id not in (sid, plate)]
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        tab.session.request_rebuild()
    assert not _layer(tab)
