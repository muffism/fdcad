"""The Roof command from the window (D2996)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot

from fdcad.samples.make import SAMPLE_DIR
from tests.ui.sweep_support import (
    close_window,
    finish,
    idle,
    install_dialogs,
    make_window,
    open_part,
    pump,
)


def test_a_new_roof_is_built_the_right_way_and_stays_so_when_edited(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FDCAD_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("FDCAD_DATA_DIR", str(tmp_path / "data"))
    install_dialogs(monkeypatch)
    win = make_window(tmp_path)
    try:
        tab = open_part(win, SAMPLE_DIR / "plate_with_holes.fdprt")
        doc = tab.session.document
        assert win.tree is not None
        win.tree.select(next(f.id for f in doc.features if f.type == "sketch"))
        win.commands.trigger("feature.roof")
        pump(5)
        finish(win, True)
        assert idle(tab)
        roof = tab.session.document.features[-1]
        assert roof.type == "roof" and roof.params["corners"] == "exact"
        win.edit_feature(roof.id)
        pump(5)
        assert win.panel is not None and win.panel.is_editing
        finish(win, True)
        assert idle(tab)
        assert tab.session.document.features[-1].params["corners"] == "exact"
    finally:
        close_window(win)
