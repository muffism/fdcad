"""A dimension changed outside its sketch leaves the other sizes alone (D3026).

Every shape here comes from a rebuild of the part as its file keeps it.
"""

from __future__ import annotations

import copy
import time
from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core import configurations as configs
from fdcad.core.document.model import Document, Feature, Param, Variable, new_document
from fdcad.core.io.fdef import load, save
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.rebuild.settled import can_settle
from fdcad.core.rebuild.values import refresh_values
from fdcad.core.sketch.model import Arc, Line, Point, Sketch, sketch_to_data
from fdcad.core.units import Kind
from fdcad.ui.commands.document import SetParam, SetVariables
from fdcad.ui.equations.commands import DocumentChange
from fdcad.ui.equations.dialog import NAME, VALUE
from fdcad.ui.main_window.feature_dims import ModelDimension, apply_value
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.property_panel.variables import VariablesPanel
from fdcad.ui.session import DocumentSession
from fdcad.ui.sketch_tools.shape_tools import SlotTool
from tests.ui.sketch_tools.p2_helpers import edit_of, free
from tests.ui.test_revolve_edge_axis import _folders, window  # noqa: F401  (fixtures)

W = 2.0
WHAT = {"line": 5.0, "across": 5.0, "up": 5.0, "length": 15.0}
VALUES = [8.0, 30.0, 60.0, 100.0]


def _slot_part(what: str, expr: str | None = None, count: int = 1) -> Document:
    """A block with slots 15 long and 2 W wide, one dimension each. ``what`` it measures."""
    sk = Sketch()
    zero = sk.add_point(0.0, 0.0, construction=True)
    sk.relate("fixed", zero)
    edit = edit_of(sk)
    for i in range(count):
        tool = SlotTool(edit)
        for x, y in ((5.0, 5.0), (20.0, 5.0), (20.0, 5.0 + W)):
            tool.click(free(x, y + 30.0 * i))
    sk = edit.sketch
    for i, m in enumerate(e for e in sk.curves(True) if isinstance(e, Line) and e.construction):
        dtype, ids = {
            "line": ("distance", [m.id, zero]),
            "across": ("horizontal_distance", [m.p1, zero]),
            "up": ("vertical_distance", [m.p1, zero]),
            "length": ("distance", [m.id]),
        }[what]
        value = WHAT[what] + (30.0 * i if what in ("line", "up") else 0.0)
        sk.dimension(dtype, ids, Param(expr or f"{value:g}", value))
    doc = new_document()
    doc.variables = [Variable("Size", Kind.LENGTH, f"{WHAT[what]:g}", WHAT[what])]
    plane = next(f.id for f in doc.features if f.type == "plane")
    data = sketch_to_data(sk)
    doc.features.append(
        Feature("f90", "sketch", "Slot", refs={"plane": {"feature": plane}}, data=data)
    )
    return doc


def _built(doc: Document) -> tuple[Sketch, list[str]]:
    """The sketch after a rebuild of the part from nothing, and what is wrong with it."""
    result = rebuild(copy.deepcopy(doc))["f90"]
    assert result.sketch is not None
    return result.sketch.model, [i.message for i in result.issues]


def _shape(doc: Document) -> list[float]:
    """Every place and radius of the rebuilt sketch."""
    sk, _issues = _built(doc)
    points = [c for e in sk.entities.values() if isinstance(e, Point) for c in sk.xy(e.id)]
    return [*points, *(sk.radius(e.id) for e in sk.curves(True) if isinstance(e, Arc))]


def _radii(doc: Document) -> list[float]:
    sk, issues = _built(doc)
    assert not issues, issues
    return [round(sk.radius(e.id), 6) for e in sk.curves(True) if isinstance(e, Arc)]


def _change(session: DocumentSession, text: str) -> None:
    dim = session.document.feature("f90").data["dimensions"][0]["id"]
    item = ModelDimension("f90", "f90", "", "", (0.0, 0.0, 0.0), Kind.LENGTH, dim=dim)
    assert apply_value(session, item, text) is None


def _set_variable(session: DocumentSession, value: float) -> None:
    variables = copy.deepcopy(session.document.variables)
    variables[0].expr, variables[0].value = f"{value:g}", value
    session.undo.push(SetVariables(session, variables))


@pytest.mark.parametrize("by", ["dimension", "variable"])
@pytest.mark.parametrize("value", VALUES)
@pytest.mark.parametrize("what", list(WHAT))
def test_the_rebuilt_part_keeps_the_width(
    qtbot: QtBot, tmp_path: Path, what: str, value: float, by: str
) -> None:
    session = DocumentSession(_slot_part(what, "=Size" if by == "variable" else None))
    session.paused = True
    kept = copy.deepcopy(session.document.features)
    start = _shape(session.document)
    if by == "variable":
        _set_variable(session, value)
    else:
        _change(session, f"{value:g}")
    after = _shape(session.document)
    assert _radii(session.document) == [W, W]
    save(session.document, tmp_path / "slot.fdcad")
    assert _shape(load(tmp_path / "slot.fdcad")) == pytest.approx(after, abs=1e-6)
    session.undo.undo()
    assert session.undo.index() == 0
    assert session.document.features == kept
    assert _shape(session.document) == start
    session.undo.redo()
    assert _shape(session.document) == after


def test_one_change_after_another_goes_on_from_the_last(qtbot: QtBot) -> None:
    session = DocumentSession(_slot_part("across"))
    session.paused = True
    for text in ("30", "100", "9", "50"):
        _change(session, text)
        assert _radii(session.document) == [W, W]


def test_a_value_changed_without_the_user_rebuilds_as_before(qtbot: QtBot) -> None:
    """A part with a changed variable that was only opened keeps its places."""
    doc = _slot_part("across", "=Size")
    doc.variables[0] = Variable("Size", Kind.LENGTH, "30", 30.0)
    before = copy.deepcopy(doc.features)
    session = DocumentSession(doc)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        session.request_rebuild()
    raw = session.document.feature("f90").data["entities"]
    assert raw == next(f for f in before if f.id == "f90").data["entities"]


def test_the_equations_manager_keeps_the_width(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    session = DocumentSession(_slot_part("across", "=Size"), None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        window.add_session(session)
    dialog = window.equations_tool.open()  # type: ignore[attr-defined]
    row = next(i for i in dialog.items() if i.text(NAME) == '"Size"')
    row.setText(VALUE, "100")
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        dialog.accept()
    assert session.report is not None
    result = session.report.results["f90"].sketch  # what the window shows
    assert result is not None and result.solve.solved
    sk = result.model
    assert [sk.radius(e.id) for e in sk.curves(True) if isinstance(e, Arc)] == pytest.approx([W, W])
    assert _radii(session.document) == [W, W]


@pytest.mark.parametrize("value", VALUES)
def test_the_variables_tab_keeps_the_width(qtbot: QtBot, value: float) -> None:
    session = DocumentSession(_slot_part("across", "=Size"))
    session.paused = True
    kept = copy.deepcopy(session.document.features)
    panel = VariablesPanel()
    qtbot.addWidget(panel)
    panel.set_session(session)
    cell = panel.table.item(0, 2)
    assert cell is not None and cell.text() == "5"
    cell.setText(f"{value:g}")
    assert session.document.variables[0].value == value
    assert _radii(session.document) == [W, W]
    session.undo.undo()
    assert session.undo.index() == 0
    assert session.document.features == kept


def test_a_feature_value_used_in_a_sketch_keeps_the_width(qtbot: QtBot) -> None:
    doc = _slot_part("across", '="depth@Far"')
    # Only its value counts here: it has no sketch, so it builds nothing.
    doc.features.insert(-1, Feature("f80", "extrude", "Far", params={"depth": Param("5", 5.0)}))
    session = DocumentSession(doc)
    session.paused = True
    session.undo.push(SetParam(session, "f80", "depth", Param("60", 60.0)))
    work = copy.deepcopy(session.document)
    refresh_values(work)
    assert work.feature("f90").data["dimensions"][0]["param"].value == 60.0
    assert _radii(session.document) == [W, W]


def test_a_part_with_a_node_graph_is_left_alone() -> None:
    doc = _slot_part("across")
    assert can_settle(doc)
    doc.graphs = [object()]
    assert not can_settle(doc)


def _with_wide(own: float | None) -> DocumentSession:
    """The part with a second configuration, with its own value or the shared one."""
    session = DocumentSession(_slot_part("across"))
    session.paused = True
    dim = session.document.feature("f90").data["dimensions"][0]["id"]
    configs.add(session.document, "Wide")
    if own is not None:
        configs.set_scoped(
            session.document, f"f90.{dim}", Param(f"{own:g}", own), "chosen", ["Wide"]
        )
    return session


def _of(doc: Document, name: str) -> list[float]:
    work = copy.deepcopy(doc)
    configs.activate(work, name)
    return _shape(work)


@pytest.mark.parametrize("own", [7.0, 20.0, 45.0])  # 45 is refused by the solver
@pytest.mark.parametrize("value", VALUES)
def test_another_configuration_with_its_own_value_stays_as_it_was(
    qtbot: QtBot, value: float, own: float
) -> None:
    session = _with_wide(own)
    before = _of(session.document, "Wide")
    _change(session, f"{value:g}")
    assert _of(session.document, "Wide") == pytest.approx(before, abs=1e-6)


@pytest.mark.parametrize("value", VALUES)
def test_a_shared_value_keeps_the_width_in_every_configuration(qtbot: QtBot, value: float) -> None:
    session = _with_wide(None)
    _change(session, f"{value:g}")
    assert _of(session.document, "Wide")[-2:] == pytest.approx([W, W], abs=1e-6)
    assert _radii(session.document) == [W, W]


def test_switching_configurations_moves_no_places(qtbot: QtBot) -> None:
    session = _with_wide(45.0)
    raw = copy.deepcopy(session.document.feature("f90").data["entities"])
    session.undo.push(DocumentChange(session, "w", lambda d: configs.activate(d, "Wide")))
    assert session.document.feature("f90").data["entities"] == raw


def test_a_large_sketch_is_left_to_the_rebuild(qtbot: QtBot) -> None:
    session = DocumentSession(_slot_part("across", count=20))
    session.paused = True
    raw = copy.deepcopy(session.document.feature("f90").data["entities"])
    started = time.perf_counter()
    _change(session, "30")
    assert time.perf_counter() - started < 1.0  # solving it took 0.2 s to 2 s
    assert session.document.feature("f90").data["entities"] == raw
