"""What a person building a part sees in the Features tab: prompts, what a command takes
from the selection, and what is selected after OK (D2961 to D2969)."""

from __future__ import annotations

from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core.features.base import FeatureError, Fix
from fdcad.core.features.preview import pick_request
from fdcad.ui.body_tools.form_widget import PickBox
from fdcad.ui.main_window.window import MainWindow
from tests.ui.test_body_tools import _hole_wall, _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


@pytest.mark.parametrize(
    ("message", "asks"),
    [
        ("Mirror 1: pick a plane in the view.", "Pick a plane in the view."),
        (
            "Mirror 1: no edges are picked. Pick edges in the view.",
            "Pick edges in the view.",
        ),
        ("Mirror 1: a vertex has no direction. Pick a plane.", ""),
        ("Mirror 1 failed: the copies do not touch the part.", ""),
    ],
)
def test_an_error_that_only_asks_for_a_pick_is_told_apart(message: str, asks: str) -> None:
    assert pick_request("Mirror 1", FeatureError(message)) == asks
    wrong = FeatureError(message, fixes=[Fix("Do it", "set_param", {})])
    assert pick_request("Mirror 1", wrong) == ""
    assert pick_request("Mirror 1", FeatureError(message, highlight=["f6/side/e4"])) == ""


@pytest.mark.parametrize(
    ("command", "asks"),
    [
        ("feature.circular_pattern", "Pick an axis in the view."),
        ("feature.linear_pattern", "Pick a direction in the view."),
        ("feature.mirror", "Pick a plane in the view."),
        ("feature.delete_face", "Pick one or more faces in the view."),
        ("feature.corner_relief", "Pick edges in the view."),
    ],
)
def test_a_new_command_asks_for_its_pick_without_red(
    qtbot: QtBot, window: MainWindow, command: str, asks: str
) -> None:
    """These opened with a red title and a red error card before anything was done (D2962)."""
    tab, _ids = _open(qtbot, window)
    count = len(tab.session.document.features)
    window.commands.actions[command].trigger()
    panel = window.panel
    assert panel is not None
    qtbot.waitUntil(lambda: panel.message.text() == asks, timeout=20000)
    assert not panel.incomplete and panel.failure.isHidden() and not panel.message.isHidden()
    panel.accept()  # OK keeps asking: it neither adds a feature nor says that one failed
    assert panel.is_editing and panel.message.text() == asks
    assert len(tab.session.document.features) == count
    panel.reject()


def test_an_edited_feature_without_its_pick_is_an_error(qtbot: QtBot, window: MainWindow) -> None:
    """Taking the pick out of a finished feature breaks it, so that stays red."""
    tab, _ids = _open(qtbot, window)
    window.commands.actions["feature.circular_pattern"].trigger()
    panel = window.panel
    assert panel is not None
    form: Any = panel.body_form
    form.take_pick([_hole_wall(tab)])
    panel.is_new = False
    axis = next(w for w in form.widgets.values() if isinstance(w, PickBox) and w.refs())
    axis.clear_all()
    axis.changed.emit()
    qtbot.waitUntil(lambda: panel.incomplete, timeout=20000)
    assert not panel.failure.isHidden() and panel.message.text() == ""
    panel.reject()
