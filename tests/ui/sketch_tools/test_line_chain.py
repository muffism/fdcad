"""Where a chain of lines ends (TOOL_SPEC T2.1 items 1 and 2)."""

from __future__ import annotations

import pytest

from fdcad.core.sketch.model import Line, Sketch
from fdcad.ui.sketch_tools.edit import SketchEdit
from fdcad.ui.sketch_tools.tools import make_tool
from tests.ui.sketch_tools.p2_helpers import click, edit_of


def _lines(edit: SketchEdit) -> list[Line]:
    return [e for e in edit.sketch.entities.values() if isinstance(e, Line)]


def test_the_chain_goes_on_through_the_origin() -> None:
    edit = edit_of()
    tool = make_tool("line", edit)
    for at in ((-20.0, 7.0), (0.0, 0.0), (15.0, 9.0)):
        click(edit, tool, *at, snapped=True)
    assert len(_lines(edit)) == 2
    assert tool.busy
    assert edit.result is not None and edit.result.solved and not edit.result.conflicting
    a, b = _lines(edit)
    assert edit.sketch.xy(b.p1) == pytest.approx(edit.sketch.xy(a.p2), abs=1e-6)


def test_the_chain_goes_on_through_the_end_of_another_line() -> None:
    sk = Sketch()
    sk.add_line(10, 10, 30, 14)
    edit = edit_of(sk)
    tool = make_tool("line", edit)
    for at in ((-8.0, 3.0), (10.0, 10.0), (4.0, 25.0)):
        click(edit, tool, *at, snapped=True)
    assert len(_lines(edit)) == 3 and tool.busy


@pytest.mark.parametrize("start", [(5.0, 6.0), (0.0, 0.0)])
def test_a_click_on_the_start_closes_the_loop_and_ends_the_chain(
    start: tuple[float, float],
) -> None:
    edit = edit_of()
    tool = make_tool("line", edit)
    for at in (start, (30.0, 8.0), (17.0, 29.0), start):
        click(edit, tool, *at, snapped=True)
    assert len(_lines(edit)) == 3
    assert not tool.busy
    # The next chain has its own start.
    for at in ((50.0, 3.0), (70.0, 9.0), start):
        click(edit, tool, *at, snapped=True)
    assert len(_lines(edit)) == 5 and tool.busy
