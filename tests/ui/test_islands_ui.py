"""Suction Cups and Islands (TR409, D1213)."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot

from fdcad.ui.main_window.window import MainWindow
from fdcad.ui.print_tools import islands_tool
from tests.ui.test_body_display import _open
from tests.ui.test_revolve_edge_axis import _folders, window  # noqa: F401  (fixtures)


def test_check_runs_and_marks(
    qtbot: QtBot,
    window: MainWindow,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tab = _open(qtbot, window)
    asked: list[str] = []
    monkeypatch.setattr(islands_tool, "ask", lambda _w, message, _c: asked.append(message) or "")
    assert islands_tool.cups_and_islands(window) is not None
    qtbot.waitUntil(
        lambda: islands_tool.LAYER in getattr(tab.viewport, "print_layers", {}), timeout=30000
    )
    assert "suction cups" in window.status.text().lower()


def test_the_message_names_only_what_was_found() -> None:
    """It said "0 suction cups (deepest 0.0 mm) and 1 floating islands"."""
    assert islands_tool.summary(0, 0.0, 1).startswith("1 floating island as the part")
    assert islands_tool.summary(1, 38.0, 0).startswith("1 suction cup (38.0 mm deep) as")
    both = islands_tool.summary(2, 4.0, 3)
    assert both.startswith("2 suction cups (deepest 4.0 mm) and 3 floating islands as")
