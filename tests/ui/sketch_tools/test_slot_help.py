"""The slot tool says what to click next and stays straight (T2.1, D277)."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot

from fdcad.ui.sketch_tools.pick_panel import PickToolPanel
from fdcad.ui.sketch_tools.tools import make_tool
from tests.ui.sketch_tools.p2_helpers import canvas_of, click, edit_of, ui_click


def test_the_prompt_follows_the_clicks(qtbot: QtBot) -> None:
    canvas, panel = canvas_of(qtbot)
    canvas.set_tool("slot")
    canvas.set_tool_option("kind", "centre_straight")
    shown = panel.findChild(PickToolPanel)
    assert shown is not None
    seen = [shown.prompt.text()]
    for at in ((0.0, 0.0), (0.0, 20.0), (4.0, 10.0)):
        ui_click(qtbot, canvas, at)
        seen.append(shown.prompt.text())
    assert seen == [
        "Click the slot center.",
        "Click an end center.",
        "Click to set the width.",
        "Click the slot center.",
    ]
    ui_click(qtbot, canvas, (30.0, 0.0))
    assert canvas._cancel_tool() is False  # Escape drops the slot in progress


@pytest.mark.parametrize("kind", ["straight", "centre_straight"])
@pytest.mark.parametrize(
    ("end", "relation"), [((0.3, 20.0), "vertical"), ((20.0, 0.3), "horizontal")]
)
def test_a_slot_drawn_along_an_axis_keeps_to_it(
    kind: str, end: tuple[float, float], relation: str
) -> None:
    edit = edit_of()
    tool = make_tool("slot", edit)
    tool.kind = kind  # type: ignore[attr-defined]
    click(edit, tool, 0.0, 0.0, snapped=True)
    click(edit, tool, *end)
    assert click(edit, tool, 6.0, 6.0)
    axis = tool.axis  # type: ignore[attr-defined]
    assert [r.entities for r in edit.sketch.relations if r.type == relation] == [[axis]]
    assert edit.result is not None and edit.result.solved and not edit.result.conflicting


def test_a_slanted_slot_gets_no_direction() -> None:
    edit = edit_of()
    tool = make_tool("slot", edit)
    for at in ((0.0, 0.0), (20.0, 9.0), (6.0, 12.0)):
        click(edit, tool, *at)
    kinds = {r.type for r in edit.sketch.relations}
    assert tool.drawn and not kinds & {"horizontal", "vertical"}
