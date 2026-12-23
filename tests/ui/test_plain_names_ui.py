"""No stored name, such as ``f6/side/e10``, reaches the user (user test finding 10, D2941)."""

from __future__ import annotations

import re

from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Feature, Param
from fdcad.core.naming.select import reference_for
from fdcad.ui.body_tools.form_widget import ref_label
from fdcad.ui.errors.panel import ErrorsPanel
from fdcad.ui.main_window.new_feature import phase2_feature
from fdcad.ui.property_panel.forms.shell_form import ShellForm
from fdcad.ui.property_panel.panel import PropertyPanel
from fdcad.ui.reference_geometry.panel import describe
from fdcad.ui.viewport.preview import make_preview
from tests.core.features.test_features import plate
from tests.ui.test_property_panel import _session

RAW = re.compile(r"\bf\d+/|\b(?:edge|vertex)\(f|\be\d+\b")


def test_messages_of_a_rebuild_and_a_preview_use_words(qtbot: QtBot) -> None:
    doc, ext = plate()
    lost = {"kind": "edge", "name": f"edge({ext}/cap/end|{ext}/side/e99)"}
    fid = doc.new_feature_id()
    params = {"fillet_type": "constant", "radius": Param("1", 1.0)}
    fillet = Feature(fid, "fillet", "Fillet 1", params=params, refs={"edges": [lost]})
    doc.features.append(fillet)
    session = _session(qtbot, doc)
    assert session.report is not None
    messages = [i.message for i in session.report.results[fid].issues]
    assert messages and not any(RAW.search(m) for m in messages), messages
    assert "of Extrude" in messages[0] or doc.feature(ext).name in messages[0]
    assert session.report.results[fid].issues[0].highlight == [lost["name"]]  # still found
    errors = ErrorsPanel()
    qtbot.addWidget(errors)
    errors.set_session(session)
    assert not RAW.search(errors.detail.toPlainText())
    shown = make_preview(doc, fillet, session.report.results)
    assert shown.geometry.error and not RAW.search(shown.geometry.error)


def test_picks_and_check_walls_use_words(qtbot: QtBot) -> None:
    doc, ext = plate()
    session = _session(qtbot, doc)
    assert session.report is not None and session.report.body is not None
    body = session.report.body
    name = doc.feature(ext).name
    for face_name, face in body.faces:
        ref = reference_for(body, face)
        assert ref is not None and face_name
        assert ref_label(doc, ref) == f"Face of {name}"
        assert describe(ref, {f.id: f.name for f in doc.features}) == f"Face of {name}"
    sketch = next(f for f in doc.features if f.type == "sketch")
    item = next(iter(sketch.data["entities"]))
    eid = item["id"] if isinstance(item, dict) else item
    assert not RAW.search(ref_label(doc, {"feature": sketch.id, "sketch_entity": eid}))
    panel = PropertyPanel()
    qtbot.addWidget(panel)
    panel.begin(session, phase2_feature(doc, "shell", "boss"), is_new=True)
    assert isinstance(panel.form, ShellForm)
    tight = f"f9/fillet/edge({ext}/cap/end|{ext}/side/e10)"
    text = panel.form.show_check([(tight, 5.6), (f"{ext}/side/e10", 6.0)], 5.6, 8.0)
    assert text.startswith("2 faces bend tighter") and not RAW.search(text)
    assert panel.form.show_check([(f"{ext}/side/e4", 5.6)], 5.6, 8.0).startswith("1 face bends")
