"""What the user sees while a command is open (D2910 to D2917): a failed preview, an empty
sketch, where a panel opens, whole rows in every frame, and prompts that stay."""

from __future__ import annotations

from typing import Any

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QRect
from PySide6.QtGui import QStatusTipEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Document
from fdcad.core.features.base import Fix
from fdcad.core.features.preview import PreviewGeometry
from fdcad.ui import strings
from fdcad.ui.layout_items import widget_at
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.property_panel.groups import Group
from fdcad.ui.property_panel.panel import PropertyPanel
from fdcad.ui.sketch_tools.edit import new_sketch_data
from tests.core.features.test_features import plate
from tests.ui.test_phase2_flow import (  # noqa: F401
    _folders,
    _settled,
    plate_tab,
    top_edges,
    window,
)


def _in_view(panel: PropertyPanel, widget: QWidget) -> bool:
    """True when all of ``widget`` is inside the panel."""
    return widget.isVisible() and panel.rect().contains(
        QRect(widget.mapTo(panel, QPoint()), widget.size())
    )


def _show(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    window.resize(1500, 900)
    window.show()
    qtbot.wait(50)


def _failed_fillet(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> tuple[DocumentTab, PropertyPanel]:
    """A fillet on two neighbouring edges of the plate, too large for both together."""
    tab, ext = plate_tab(qtbot, window)
    _show(qtbot, window)
    window.insert_feature("fillet", "boss")
    panel = window.panel
    assert panel is not None and panel.form is not None and window.preview is not None
    report = tab.session.report
    assert report is not None and report.body is not None
    panel.form.fields["radius"].edit.setText("9.9")
    edges = top_edges(tab, ext)
    with qtbot.waitSignal(window.preview.checked, timeout=20000):
        panel.form.take_shapes(report.body, edges[:4])
    if not panel.failure.isVisible():
        with qtbot.waitSignal(window.preview.checked, timeout=20000):
            panel.form.fields["radius"].edit.setText("60")
    qtbot.wait(50)
    return tab, panel


def test_a_failed_fillet_says_so_under_ok(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    _tab, panel = _failed_fillet(qtbot, window)
    assert panel.incomplete and "color" in panel.title.styleSheet()
    assert "failed" in panel.failure.label.text()
    assert _in_view(panel, panel.failure)
    assert panel.failure.y() < panel.groups_scroll.y()
    for i in range(panel.failure.buttons.count()):
        button = widget_at(panel.failure.buttons, i)
        assert button is not None and _in_view(panel, button)
    assert window.preview is not None and window.preview.data is None
    panel.reject()
    assert panel.failure.isHidden() and panel.failure_box.isHidden()


def test_a_part_result_is_a_failure(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    """The kernel gives back the edges it could round, with an error: the title stayed
    black and the preview showed one round of two (D2910)."""
    tab, ext = plate_tab(qtbot, window)
    window.insert_feature("fillet", "boss")
    panel, preview = window.panel, window.preview
    assert panel is not None and panel.form is not None and preview is not None
    report = tab.session.report
    assert report is not None and report.body is not None
    with qtbot.waitSignal(preview.ready, timeout=20000):
        panel.form.take_shapes(report.body, top_edges(tab, ext)[:1])
    assert preview.data is not None and not panel.incomplete
    good = preview.data
    half = PreviewGeometry(good.geometry.shape, error="Fillet 1 failed on 1 of 2 edges.")
    from fdcad.ui.viewport.preview import PreviewData

    preview._done(PreviewData(half), preview._generation)
    assert preview.data is None  # the half result is not shown as the preview
    assert panel.incomplete and not panel.failure.isHidden()
    panel.reject()


def test_ok_on_a_failure_says_it_once(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    tab, panel = _failed_fillet(qtbot, window)
    panel.form.fields["radius"].edit.setText("60")
    panel.accept()
    qtbot.waitUntil(lambda: panel.is_editing, timeout=20000)
    _settled(qtbot, tab)
    qtbot.waitUntil(lambda: "failed" in panel.failure.label.text(), timeout=20000)
    qtbot.wait(300)
    text = panel.failure.label.text()
    assert text.count("was not applied") == 1 and text.count("Fillet 1 failed") <= 1
    assert panel.message.isHidden()  # not said a second time
    panel.form.fields["radius"].edit.setText("1")
    assert "was not applied" not in panel.failure.label.text()
    panel.reject()


def test_a_fix_fills_in_the_value_of_a_panel_without_a_form(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    tab, ext = plate_tab(qtbot, window)
    window.edit_feature(ext)
    panel = window.panel
    assert panel is not None and panel.form is None
    fix = Fix("Use 4 mm", "set_param", {"param": "depth", "value": 4.0})
    fixes = [fix, Fix("Other", "add_refs")]
    panel.preview_checked(PreviewGeometry(None, error="It failed.", fixes=fixes))
    assert panel.failure.buttons.count() == 1
    widget_at(panel.failure.buttons, 0).click()
    assert panel.values["depth"].edit.text() == "4"
    panel.reject()
    _settled(qtbot, tab)


def test_extrude_on_an_empty_sketch_says_what_to_do(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    doc, ext = plate()
    sketch = next(f for f in doc.features if f.type == "sketch")
    sketch.data = new_sketch_data()
    doc.features = [f for f in doc.features if f.id != ext]
    tab = _tab(qtbot, window, doc)
    _show(qtbot, window)
    assert window.tree is not None and window.preview is not None
    window.tree.select(sketch.id)
    with qtbot.waitSignal(window.preview.checked, timeout=20000):
        window.insert_feature("extrude", "boss")
    panel = window.panel
    assert panel is not None and panel.incomplete
    qtbot.wait(50)
    text = panel.failure.label.text()
    assert "is empty" in text and "draw a closed shape" in text
    assert _in_view(panel, panel.failure)
    panel.reject()
    _settled(qtbot, tab)


def _tab(qtbot: QtBot, window: MainWindow, doc: Document) -> DocumentTab:  # noqa: F811
    from fdcad.ui.session import DocumentSession

    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        window.add_session(session)
    tab = window.current
    assert tab is not None
    return tab


@pytest.mark.parametrize("ftype", ["fillet", "chamfer", "shell", "draft"])
def test_a_new_feature_opens_at_the_top(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
    ftype: str,
) -> None:
    """D2912: the picks come first, so they are in view, and so is the first value."""
    plate_tab(qtbot, window)
    _show(qtbot, window)
    window.insert_feature(ftype, "boss")
    qtbot.wait(100)
    panel = window.panel
    assert panel is not None and panel.form is not None
    assert panel.groups_scroll.verticalScrollBar().value() == 0
    field = panel.form.fields[type(panel.form).first_param]
    assert _in_view(panel, field), (field.mapTo(panel, QPoint()), panel.size())
    panel.reject()


def test_a_pick_list_is_as_tall_as_its_picks(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    tab, ext = plate_tab(qtbot, window)
    window.insert_feature("fillet", "boss")
    panel, report = window.panel, tab.session.report
    assert panel is not None and panel.form is not None
    assert report is not None and report.body is not None
    picks = panel.form.items
    empty = picks.list.height()
    assert empty < 3 * picks.fontMetrics().height() and picks.remove.isHidden()
    panel.form.take_shapes(report.body, top_edges(tab, ext)[:1])
    one = picks.list.height()
    panel.form.take_shapes(report.body, top_edges(tab, ext)[:4])
    assert one < picks.list.height() and not picks.remove.isHidden()
    assert not picks.list.verticalScrollBar().maximum()
    for i in range(20):
        picks.add({"kind": "edge", "name": f"edge(a|b{i})"})
    assert picks.list.height() < 12 * picks.fontMetrics().height()  # it scrolls from here
    picks.clear_all()
    assert picks.list.height() == empty and picks.remove.isHidden()
    panel.reject()


def test_a_long_pick_name_does_not_bring_a_scroll_bar(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    """The scroll bar for "Edge of Nut and Nut Hole" covered half of the only row."""
    plate_tab(qtbot, window)
    window.insert_feature("fillet", "boss")
    panel = window.panel
    assert panel is not None and panel.form is not None
    picks = panel.form.items
    picks.add(
        {"kind": "edge", "name": "edge(a|b)"}, "Edge of Mounting Plate and Countersunk Hole 12"
    )
    item, view = picks.list.item(0), picks.list.viewport()
    assert not picks.list.horizontalScrollBar().maximum()
    assert not picks.list.horizontalScrollBar().isVisible()
    row = picks.list.visualItemRect(item)
    assert row.width() <= view.width() and row.height() <= view.height()
    assert "Countersunk Hole 12" in item.toolTip()  # the whole name
    panel.reject()


class _Frames(QObject):
    """Notes every frame of the panel that has a group lower than its rows need."""

    def __init__(self, box: QWidget) -> None:
        super().__init__()
        self.box, self.bad, self.count = box, [], 0  # type: ignore[var-annotated]
        box.installEventFilter(self)

    def eventFilter(self, _watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Paint:
            self.count += 1
            for group in self.box.findChildren(Group):
                layout = group.layout()
                if group.isVisible() and layout is not None:
                    need = layout.totalHeightForWidth(group.width())
                    if group.height() < need - 1:
                        self.bad.append((self.count, group.title_text, group.height(), need))
        return False

    def step(self) -> None:
        """Let the event loop turn, with a chance for a frame before every turn."""
        for _ in range(25):
            self.box.repaint()
            QApplication.processEvents()
        QTest.qWait(250)


def test_no_frame_shows_rows_over_each_other(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    """D2913: a pick or a message that needed more height drew one frame with the rows of
    every group squeezed together."""
    tab, ext = plate_tab(qtbot, window)
    _show(qtbot, window)
    window.insert_feature("fillet", "boss")
    panel, report, preview = window.panel, tab.session.report, window.preview
    assert panel is not None and panel.form is not None and preview is not None
    assert report is not None and report.body is not None
    qtbot.wait(300)
    frames = _Frames(panel.groups_box)
    for edge in top_edges(tab, ext):
        panel.form.take_shapes(report.body, [edge])
        frames.step()
    with qtbot.waitSignal(preview.checked, timeout=20000, check_params_cb=lambda g: bool(g.error)):
        panel.form.fields["radius"].edit.setText("60")
    frames.step()
    panel.form.multiple.setChecked(True)
    frames.step()
    assert frames.count and not frames.bad
    panel.reject()


def _hover(window: MainWindow, tip: str) -> None:  # noqa: F811
    QApplication.sendEvent(window, QStatusTipEvent(tip))


def test_an_answer_takes_the_description_of_the_button_away(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
) -> None:
    """The mouse still rests on the button just clicked: its description hid the answer."""
    plate_tab(qtbot, window)
    _show(qtbot, window)
    bar = window.statusBar()
    _hover(window, "Bends a flange up from an edge.")
    assert bar.currentMessage() and not window.status.isVisible()
    window.commands.actions["feature.edge_flange"].trigger()  # needs a sheet first
    assert not bar.currentMessage() and window.status.isVisible()
    _hover(window, "Hollows the part.")
    window.status.setText(strings.READY)  # says nothing, so it takes nothing away
    assert bar.currentMessage() == "Hollows the part."


def test_the_prompt_stays_while_a_pick_is_awaited(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    tab, _ext = plate_tab(qtbot, window)
    _show(qtbot, window)
    mode, bar = window.sketch_mode, window.statusBar()
    assert mode is not None and window.tree is not None
    window.tree.setCurrentItem(None)  # type: ignore[arg-type]
    _hover(window, "Starts a sketch.")
    assert bar.currentMessage() == "Starts a sketch."  # nothing waits: it shows
    mode.start()
    assert mode.picker.active
    assert window.status.text() == strings.SELECT_PLANE and not bar.currentMessage()
    _hover(window, "Hollows the part.")
    assert not bar.currentMessage() and window.status.isVisible()
    plane = next(f for f in tab.session.document.features if f.type == "plane")
    mode.picker.pick({"feature": plane.id})
    qtbot.waitUntil(lambda: mode.canvas is not None, timeout=5000)
    assert window.status.text() != strings.SELECT_PLANE
    assert mode.canvas is not None
    mode.canvas.set_tool("line")
    prompt = window.status.text()
    _hover(window, "Hollows the part.")
    assert not bar.currentMessage() and window.status.text() == prompt
    mode.canvas.set_tool(None)
    _hover(window, "Hollows the part.")
    assert bar.currentMessage() == "Hollows the part."
    mode.cancel()


def test_a_new_sketch_is_empty_not_defined(qtbot: QtBot, window: MainWindow) -> None:  # noqa: F811
    tab, _ext = plate_tab(qtbot, window)
    mode = window.sketch_mode
    assert mode is not None
    plane = next(f for f in tab.session.document.features if f.type == "plane")
    mode.start(plane_id=plane.id)
    qtbot.waitUntil(lambda: mode.canvas is not None, timeout=5000)
    canvas, panel = mode.canvas, mode.panel
    assert canvas is not None and panel is not None
    assert window.sketch_status.text() == strings.SKETCH_STATUS["empty"]
    assert window.sketch_status.state == "empty"
    assert strings.SKETCH_STATUS["empty"] in panel.status.text()
    sketch: Any = canvas.edit.sketch
    sketch.add_line(0.0, 0.0, 5.0, 1.0)
    canvas.changed()
    assert "Empty" not in window.sketch_status.text()
    mode.cancel()
