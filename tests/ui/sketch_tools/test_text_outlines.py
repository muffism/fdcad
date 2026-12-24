"""Sketch text drawn in the sketch editor (D2951)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage
from pytestqt.qtbot import QtBot

from fdcad.core.sketch.model import Line, Sketch
from fdcad.core.sketch.text import SketchText
from fdcad.ui import strings
from fdcad.ui.sketch_tools import text_outlines
from fdcad.ui.sketch_tools.canvas import SketchCanvas
from tests.ui.sketch_tools.p2_helpers import canvas_of, pos


def _wait(qtbot: QtBot, canvas: SketchCanvas) -> None:
    """Until the outlines on screen are those of the sketch as it is now."""

    def ready() -> bool:
        items = canvas.text_outlines._items()
        shown = canvas.text_outlines.shown
        return set(shown) == set(items) and all(shown[t][0] == items[t][0] for t in items)

    canvas.update()
    qtbot.waitUntil(ready, timeout=20000)


def _ink(canvas: SketchCanvas, at: tuple[float, float]) -> bool:
    """True when something dark is drawn within 2 pixels of a sketch point."""
    image: QImage = canvas.grab().toImage()
    p = pos(canvas, at)
    around = [(p.x() + dx, p.y() + dy) for dx in range(-2, 3) for dy in range(-2, 3)]
    return any(QColor(image.pixel(x, y)).lightness() < 90 for x, y in around)


def _left_edge(canvas: SketchCanvas) -> tuple[float, float]:
    """The middle of the upright of the letter I or L in ``t1``."""
    box = canvas.text_outlines.bounds()
    return box.left(), box.center().y()


def _text(**kw: object) -> Sketch:
    return Sketch(texts=[SketchText("t1", "I", height=20.0, **kw)])  # type: ignore[arg-type]


@pytest.mark.parametrize("turned", [False, True])
def test_text_is_drawn_where_it_stands(qtbot: QtBot, turned: bool) -> None:
    canvas, _panel = canvas_of(qtbot, _text(x=10.0, y=5.0))
    canvas.turned = turned
    _wait(qtbot, canvas)
    box = canvas.text_outlines.bounds()
    assert box.left() > 10.0 and box.top() == pytest.approx(5.0, abs=0.5)
    assert box.height() > 12.0
    assert _ink(canvas, _left_edge(canvas))
    assert not _ink(canvas, (box.right() + 5.0, box.center().y()))


def test_a_changed_text_or_curve_is_drawn_again(qtbot: QtBot) -> None:
    sketch = Sketch()
    line = sketch.add_line(0, 0, 40, 0)
    sketch.texts = [SketchText("t1", "I", height=10.0, curve=line)]
    canvas, _panel = canvas_of(qtbot, sketch)
    _wait(qtbot, canvas)
    before = canvas.text_outlines.bounds()
    ent = canvas.edit.sketch.entities[line]
    assert isinstance(ent, Line)

    def raise_line() -> None:
        for pid in (ent.p1, ent.p2):
            canvas.edit.sketch.entities[pid].y = 8.0  # type: ignore[union-attr]

    canvas.run(raise_line)
    _wait(qtbot, canvas)
    after = canvas.text_outlines.bounds()
    assert after.top() == pytest.approx(before.top() + 8.0, abs=1e-6)
    canvas.undo()
    _wait(qtbot, canvas)
    assert canvas.text_outlines.bounds() == before


def test_the_message_goes_when_the_deleted_curve_comes_back(qtbot: QtBot) -> None:
    sketch = Sketch()
    line = sketch.add_line(0, 0, 40, 0)
    sketch.texts = [SketchText("t1", "I", height=10.0, curve=line)]
    canvas, _panel = canvas_of(qtbot, sketch)
    _wait(qtbot, canvas)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.selection = [line]
    canvas.delete_selection()
    _wait(qtbot, canvas)
    assert "was deleted" in notes[-1]
    canvas.undo()
    _wait(qtbot, canvas)
    assert notes[-1] == strings.READY


def test_a_failed_text_gives_a_message_once_and_the_rest_still_shows(qtbot: QtBot) -> None:
    sketch = _text(x=10.0)
    sketch.texts.append(SketchText("t2", "A", curve="gone"))
    canvas, _panel = canvas_of(qtbot, sketch)
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    _wait(qtbot, canvas)
    canvas.grab()
    canvas.grab()
    assert [n for n in notes if "t2" in n and "was deleted" in n] == notes
    assert len(notes) == 1
    assert canvas.text_outlines.shown["t2"][1] is None
    assert _ink(canvas, _left_edge(canvas))


def test_fields_show_their_value(qtbot: QtBot) -> None:
    sketch = Sketch(texts=[SketchText("t1", "{w}", height=10.0)])
    canvas, _panel = canvas_of(qtbot, sketch)
    canvas.text_outlines.field_values = lambda _sketch: {"w": 1}
    _wait(qtbot, canvas)
    assert canvas.text_outlines.bounds().width() < 8.0  # "1", not "{w}"


def test_far_text_is_fitted_when_the_sketch_opens(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot, _text(x=900.0, y=300.0))
    canvas.fit()
    _wait(qtbot, canvas)
    box = canvas.text_outlines.bounds()
    corner = canvas.to_screen((box.right(), box.bottom()))
    assert QRectF(canvas.rect()).contains(corner)


def test_the_view_the_user_chose_stays(qtbot: QtBot) -> None:
    canvas, _panel = canvas_of(qtbot, _text(x=900.0))
    canvas.fit()
    canvas.center = (5.0, 5.0)
    _wait(qtbot, canvas)
    assert canvas.center == (5.0, 5.0)


def _hold_jobs(monkeypatch: pytest.MonkeyPatch) -> list[text_outlines.OutlineJob]:
    """Outline jobs wait here instead of running, so a test decides when one is done."""
    held: list[text_outlines.OutlineJob] = []
    monkeypatch.setattr(text_outlines, "start_job", lambda _pool, job: held.append(job))
    return held


def test_a_late_result_for_deleted_text_does_not_move_the_view(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = _hold_jobs(monkeypatch)
    canvas, _panel = canvas_of(qtbot, _text(x=900.0))
    canvas.fit()
    canvas.grab()
    view = canvas.scale, canvas.center
    assert len(held) == 1
    canvas.edit.sketch.texts = []
    held[0].run()
    assert (canvas.scale, canvas.center) == view
    assert not canvas.text_outlines.shown


def test_a_late_result_for_changed_text_is_not_shown_or_reported(
    qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = _hold_jobs(monkeypatch)
    canvas, _panel = canvas_of(qtbot, Sketch(texts=[SketchText("t1", "I", curve="gone")]))
    notes: list[str] = []
    canvas.status_message.connect(notes.append)
    canvas.grab()
    canvas.edit.sketch.texts = [SketchText("t1", "I", height=20.0)]
    held.pop().run()
    assert not notes and not canvas.text_outlines.shown
    canvas.grab()  # the text as it is now still gets its turn
    held.pop().run()
    assert canvas.text_outlines.shown["t1"][1] is not None


def test_a_font_that_is_not_there_is_named(qtbot: QtBot) -> None:
    """D3022: the text was drawn in Arial without a word."""
    canvas, _panel = canvas_of(qtbot)
    shown: list[str] = []
    canvas.status_message.connect(shown.append)
    canvas.edit.sketch.texts = [
        SketchText("t1", "A", font="No Such Font 123"),
        SketchText("t2", "B", y=20.0),
    ]
    _wait(qtbot, canvas)
    said = [s for s in shown if "is drawn in" in s]
    assert len(said) == 1 and "t1" in said[0] and "No Such Font 123" in said[0]
