"""The Variables tab agrees with the equations manager (bug hunt, v1.0)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit
from pytestqt.qtbot import QtBot

from fdcad.core import configurations as configs
from fdcad.core.document.model import Document, Param, Variable
from fdcad.core.units import Kind
from fdcad.ui.equations.commands import DocumentChange
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.property_panel.variables import VariablesPanel
from fdcad.ui.session import DocumentSession
from tests.core.equations.test_equations import _plate
from tests.ui.test_revolve_edge_axis import _folders, window  # noqa: F401  (fixtures)


def _open(qtbot: QtBot, window: MainWindow, doc: Document) -> DocumentTab:  # noqa: F811
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        tab = window.add_session(session)
    return tab


def _tab(window: MainWindow) -> VariablesPanel:  # noqa: F811
    assert window.variables is not None
    return window.variables


def test_edits_keep_comments_and_feature_value_formulas(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    doc = _plate()
    doc.variables[0].comment = "plate width"
    doc.variables.append(Variable("Deep", Kind.LENGTH, '="depth@Extrude 1" * 2', 20.0, "twice"))
    tab = _open(qtbot, window, doc)
    panel = _tab(window)
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.table.item(0, 2).setText("70")
    assert panel.message.text() == ""
    variables = tab.session.document.variables
    assert [(v.name, v.expr, v.value, v.comment) for v in variables] == [
        ("Width", "70", 70.0, "plate width"),
        ("Deep", '="depth@Extrude 1" * 2', 20.0, "twice"),
    ]


def test_renamed_and_removed_variables_take_their_configured_values(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    doc = _plate()
    doc.variables.append(Variable("Spare", Kind.LENGTH, "5", 5.0))
    tab = _open(qtbot, window, doc)
    session = tab.session
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        session.undo.push(DocumentChange(session, "add", lambda d: configs.add(d, "Long")))
    for name, value in (("Width", 80.0), ("Spare", 7.0)):
        path, param = f"var.{name}", Param(f"{value:g}", value)
        session.undo.push(
            DocumentChange(
                session, "w", lambda d, p=path, v=param: configs.set_scoped(d, p, v, "this")
            )
        )
    panel = _tab(window)
    panel.refresh()
    panel.table.item(0, 0).setText("W")
    panel.table.setCurrentCell(1, 0)
    panel.remove_row()
    doc = session.document
    assert configs.configured_paths(doc) == ["var.W"]
    assert [v.name for v in doc.variables] == ["W"]
    session.undo.undo()  # the removal
    assert configs.configured_paths(session.document) == ["var.Spare", "var.W"]


def test_typing_goes_on_from_name_to_expression_while_the_part_rebuilds(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    """Tab after a name lost the keyboard: the rebuild filled the table again (v1.0.1)."""
    tab = _open(qtbot, window, _plate())
    panel = _tab(window)
    window.show()
    assert window.left is not None
    window.left.setCurrentWidget(panel)
    window.activateWindow()
    panel.add_row()
    editor = panel.table.focusWidget()
    assert isinstance(editor, QLineEdit)  # the new row's name is being typed
    assert editor.text() == "Var1" == editor.selectedText()
    QTest.keyClicks(editor, "Inset")
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        QTest.keyClick(editor, Qt.Key.Key_Tab)
        qtbot.waitUntil(lambda: panel.table.currentColumn() == 2, timeout=5000)
        editor = panel.table.focusWidget()
        assert isinstance(editor, QLineEdit)
        QTest.keyClicks(editor, "12")
    assert editor.text() == "12"  # the rebuild's end left the open cell alone
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        QTest.keyClick(editor, Qt.Key.Key_Return)
    last = tab.session.document.variables[-1]
    assert (last.name, last.expr, last.value) == ("Inset", "12", 12.0)
    assert panel.table.item(panel.table.rowCount() - 1, 3).text() == "12.00 mm"


def test_the_kind_box_shows_its_whole_word(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    _open(qtbot, window, _plate())
    panel = _tab(window)
    box = panel.table.cellWidget(0, 1)
    assert box is not None
    assert panel.table.columnWidth(1) >= box.sizeHint().width()


def test_an_edit_keeps_what_the_table_does_not_show(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    """Any edit here dropped the group, type, allowed values and CSV file of every variable."""
    doc = _plate()
    doc.variables[0].allowed = {"min": 10.0, "max": 200.0}
    doc.variables[0].group = "Plate"
    lookup = {"file": "sizes.csv", "row": "A", "column": "Deep"}
    doc.variables.append(Variable("Deep", Kind.LENGTH, "5", 5.0, lookup=dict(lookup)))
    doc.variables.append(Variable("Label", Kind.NUMBER, "Front panel", 0.0, type="text"))
    doc.variables.append(Variable("Holes", Kind.NUMBER, "yes", 1.0, type="yes_no"))
    tab = _open(qtbot, window, doc)
    panel = _tab(window)
    assert [panel.table.item(r, 3).text() for r in (2, 3)] == ["Front panel", "Yes"]
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.table.item(0, 2).setText("70")
    assert panel.message.text() == ""
    width, deep, label, holes = tab.session.document.variables
    assert (width.expr, width.allowed, width.group) == ("70", {"min": 10.0, "max": 200.0}, "Plate")
    assert (deep.lookup, label.type, holes.type) == (lookup, "text", "yes_no")


def test_a_unit_sets_the_kind_and_a_unit_is_no_name(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    tab = _open(qtbot, window, _plate())
    panel = _tab(window)
    panel.add_row()
    row = panel.table.rowCount() - 1
    panel.table.item(row, 2).setText("45deg")
    assert panel.message.text() == ""
    assert tab.session.document.variables[-1].kind is Kind.ANGLE
    panel.table.item(row, 0).setText("mm")
    assert "mm" in panel.message.text()
    assert tab.session.document.variables[-1].name == "Var1"
