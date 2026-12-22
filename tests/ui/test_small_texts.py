"""Texts that read badly in the user test (finding 19, D2943)."""

from __future__ import annotations

from fdcad.ui import strings
from fdcad.ui.main_window.status_bar import sketch_state


def test_counts_read_well_for_one() -> None:
    text = strings.SKETCH_STATUS["under"].format(dof=1)
    assert "1 degrees" not in text and sketch_state(text) == "under"
    assert "(s)" not in strings.SELECTED_COUNT
    assert "&" not in strings.SAVE_AS_TITLE  # the title of the file dialog
