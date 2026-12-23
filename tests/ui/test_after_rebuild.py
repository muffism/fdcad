"""What the window does right after a rebuild of a large part (D2988)."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from fdcad.core import body_folders, body_visibility
from fdcad.core.cache import disk
from fdcad.core.document.model import Document
from fdcad.core.io import fdef
from fdcad.core.printing import body_roles
from fdcad.ui.commands.document import SetParam
from fdcad.ui.main_window import visibility
from fdcad.ui.session import DocumentSession
from tests.ui.sweep_support import close_window, idle, install_dialogs, make_window, open_part

SAMPLE = Path(__file__).resolve().parents[2] / "samples" / "bracket.fdprt"


def test_the_shape_cache_is_written_after_the_window_is_drawn_and_only_once(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The write wants Python's lock for seconds on the gearbox. It started before the
    tree filled its rows, which then took up to 3 s, and ran again after each undo."""
    path = tmp_path / "part.fdprt"
    path.write_bytes(SAMPLE.read_bytes())
    order: list[str] = []
    store = disk.store

    def note(*args: Any) -> None:
        order.append("write")
        store(*args)

    monkeypatch.setattr(disk, "store", note)
    session = DocumentSession.open(path)
    session.rebuilt.connect(lambda _r: order.append("draw"))

    def rebuild(action: Any) -> None:
        with qtbot.waitSignal(session.rebuilt, timeout=20000):
            action()
        qtbot.waitUntil(lambda: not session.is_rebuilding, timeout=20000)
        time.sleep(0.1)

    rebuild(session.request_rebuild)
    assert "write" not in order  # it waits a moment
    session.wait_cache(30.0)
    assert order[-1] == "write" and order.count("write") == 1
    extrude = next(f for f in session.document.features if f.type == "extrude")
    param = extrude.params["depth"]
    from fdcad.core.document.model import Param

    longer = Param(f"{param.value + 1}", param.value + 1)  # type: ignore[union-attr]
    rebuild(lambda: session.undo.push(SetParam(session, extrude.id, "depth", longer)))
    rebuild(session.undo.undo)
    session.wait_cache(30.0)
    assert order.count("write") == 1  # the saved part again: it is there already
    for file in disk.cache_dir().glob("*.json"):
        file.unlink()  # the user emptied the cache
    rebuild(session.undo.redo)
    rebuild(session.undo.undo)
    session.wait_cache(30.0)
    assert order.count("write") == 2
    session.close()


def test_saving_does_not_wait_for_the_write_before(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    let_end, wrote = threading.Event(), []
    monkeypatch.setattr(disk, "store", lambda key, *_a: (let_end.wait(30), wrote.append(key)))
    session = DocumentSession.open(SAMPLE)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        session.request_rebuild()
    qtbot.waitUntil(lambda: not session.is_rebuilding, timeout=20000)
    try:
        start = time.monotonic()
        session.save(tmp_path / "one.fdprt")
        session._stored = ("", None)  # as if the part were another one
        session.save(tmp_path / "two.fdprt")
        assert time.monotonic() - start < 10.0
        assert wrote == []
    finally:
        let_end.set()
    session.wait_cache(30.0)
    assert len(wrote) >= 2  # both, in their order
    session.close()


def test_bodies_without_marks_are_not_named(monkeypatch: pytest.MonkeyPatch) -> None:
    """A part with 40 bodies had the names of all its faces looked up three times."""
    from fdcad.core.rebuild.runner import rebuild

    doc: Document = fdef.load(SAMPLE.with_name("multibody_split_part.fdprt"))
    body = next(r.body for r in reversed(rebuild(doc).values()) if r.body is not None)
    count = len(body_visibility.body_names(body))
    assert count > 1
    doc.appearance.pop("body_folders", None)
    doc.appearance.pop("body_roles", None)
    monkeypatch.setattr(body_visibility, "body_names", lambda _n: pytest.fail("named"))
    assert body_folders.folders_of(doc, body) == [None] * count
    assert body_roles.roles_of(doc, body) == ["part"] * count
    assert body_roles.roles_of(doc, None) == body_folders.folders_of(doc, None) == []


def test_the_tree_looks_for_sketch_users_once(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install_dialogs(monkeypatch)
    window = make_window(tmp_path)
    tab = open_part(window, SAMPLE)
    assert idle(tab)
    calls: list[int] = []
    find = visibility.sketch_users
    monkeypatch.setattr(visibility, "sketch_users", lambda doc: (calls.append(1), find(doc))[1])
    assert window.tree is not None
    window.tree.refresh()
    close_window(window)
    assert len(calls) == 1
