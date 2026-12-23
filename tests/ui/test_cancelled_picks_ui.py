"""What a command leaves for the next one (user test finding 12, D2944)."""

from __future__ import annotations

from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Param
from fdcad.ui.main_window.new_feature import phase2_feature
from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.property_panel.forms.base import REMEMBERED, remember
from fdcad.ui.property_panel.forms.chamfer_form import ChamferForm
from fdcad.ui.property_panel.forms.fillet_form import FilletForm
from tests.core.naming.test_weak_names import all_edges
from tests.ui.test_body_tools import _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


def _listen(window: MainWindow) -> list[bool]:
    """Count the calls that clear the view's selection (there is no 3D view offscreen)."""
    assert window.current is not None
    calls: list[bool] = []
    view: Any = window.current.viewport
    view.clear_selection = lambda: calls.append(True)
    return calls


def test_cancel_drops_the_picks_and_ok_takes_the_selection(
    qtbot: QtBot, window: MainWindow
) -> None:
    tab, _ids = _open(qtbot, window)
    assert window.panel is not None and tab.session.report is not None
    body = tab.session.report.body
    assert body is not None
    calls = _listen(window)
    tab.selection = all_edges(body.shape)[:1]
    window.commands.actions["feature.fillet"].trigger()
    form: Any = window.panel.form
    assert len(form.items.refs()) == 1 and not calls  # picked first, then the command
    window.panel.reject()
    assert calls


def test_cancel_of_a_new_plane_drops_the_picks(qtbot: QtBot, window: MainWindow) -> None:
    _open(qtbot, window)
    calls = _listen(window)
    window.commands.actions["feature.ref_plane"].trigger()
    panel = window.reference_tool.panel
    assert panel is not None
    panel.cancel_button.click()
    assert calls and window.reference_tool.panel is None


@pytest.mark.parametrize(
    ("ftype", "keys", "kind", "size"),
    [
        ("fillet", FilletForm.remembered_keys, "fillet_type", "radius"),
        ("chamfer", ChamferForm.remembered_keys, "chamfer_type", "distance"),
    ],
)
def test_the_size_is_remembered_but_not_the_type(
    ftype: str, keys: tuple[str, ...], kind: str, size: str
) -> None:
    from fdcad.core.document.model import new_document

    doc = new_document()
    fresh = phase2_feature(doc, ftype, "boss").params[kind]
    done = phase2_feature(doc, ftype, "boss")
    done.params.update({kind: "full_round" if ftype == "fillet" else "vertex", size: Param("3", 3)})
    try:
        remember(done, keys)
        again = phase2_feature(doc, ftype, "boss")
    finally:
        REMEMBERED.clear()
    assert again.params[kind] == fresh and again.params[size] == Param("3", 3)
