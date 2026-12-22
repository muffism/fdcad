"""Values the tooltip says may be left empty (D1022, D891): OK takes them empty."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot

from fdcad.ui import strings
from fdcad.ui.body_tools import flow
from fdcad.ui.body_tools.forms import FORMS
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.strings_phase3 import TIPS
from tests.ui.test_body_tools import _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def test_a_sensor_needs_only_one_limit(qtbot: QtBot, window: MainWindow) -> None:
    tab, _ids = _open(qtbot, window)
    assert flow.start(window, "feature.sensor")
    panel = window.panel
    assert panel is not None and panel.body_form is not None
    low, high = (panel.body_form.widgets[n] for n in ("low", "high"))
    assert low.info.text() == strings.VALUE_NOT_SET and not low.edit.property("invalid")
    high.edit.setText("500")
    panel.accept()
    made = tab.session.document.features[-1]
    assert made.type == "sensor" and not window.editing
    assert made.params["high"].value == 500 and "low" not in made.params


def test_wrong_text_is_still_wrong(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    assert flow.start(window, "feature.sensor")
    panel = window.panel
    assert panel is not None and panel.body_form is not None
    low = panel.body_form.widgets["low"]
    low.edit.setText("abc")
    assert low.edit.property("invalid") and low.info.text() != strings.VALUE_NOT_SET
    panel.reject()


@pytest.mark.parametrize("ftype", sorted(FORMS))
def test_a_value_that_may_be_empty_says_so(ftype: str) -> None:
    for spec in FORMS[ftype].fields():
        if spec.kind == "value":
            assert spec.optional == ("mpty" in TIPS.get(spec.name, "")), spec.name
