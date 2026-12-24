"""Sketch text drawn in the sketch editor (DECISIONS D2951, IDEAS 89).

The letter outlines come from the kernel, so a job works them out off the UI thread
(CLAUDE.md rule 2) and the canvas keeps them until the text, or the curve it follows,
changes. The old outlines stay on screen while the new ones are worked out. The text
is drawn only: it cannot be picked or dragged.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from fdcad.core.kernel import kernel_job
from fdcad.core.sketch.model import Sketch
from fdcad.core.sketch.text import SketchText
from fdcad.core.sketch.text_outline import followed, outline_key
from fdcad.ui import strings
from fdcad.ui.background import start_job
from fdcad.ui.sketch_tools import tool_text

if TYPE_CHECKING:
    from fdcad.ui.sketch_tools.canvas import SketchCanvas


class _Signals(QObject):
    done = Signal(object)


class OutlineJob(QRunnable):
    """Works out the outlines of some text items: ``items`` maps a text id to its key
    and a small sketch with the text and the curve it follows."""

    def __init__(self, items: dict[str, tuple[str, Sketch]]) -> None:
        super().__init__()
        self.items = items
        #: Text id to the font it asks for and the font drawn in its place (D3022).
        self.replaced: dict[str, tuple[str, str]] = {}
        self.signals = _Signals()

    @kernel_job
    def run(self) -> None:
        from fdcad.core.sketch.text import TextError, replaced_font
        from fdcad.core.sketch.text_outline import outline_loops

        out: dict[str, tuple[str, QPainterPath | str]] = {}
        for tid, (key, sketch) in self.items.items():
            try:
                text = sketch.texts[0]
                out[tid] = (key, _path(outline_loops(sketch, text)))
                if used := replaced_font(text.font):
                    self.replaced[tid] = (text.font, used)
            except TextError as exc:
                out[tid] = (key, str(exc))
            except Exception:  # a kernel failure must not break sketching
                out[tid] = (key, tool_text.TEXT_NOT_DRAWN)
        self.signals.done.emit(out)


def _path(loops: list[list[tuple[float, float]]]) -> QPainterPath:
    path = QPainterPath()
    for loop in loops:
        path.addPolygon(QPolygonF([QPointF(x, y) for x, y in loop]))
        path.closeSubpath()
    return path


class TextOutlines(QObject):
    """The outlines of the text items of one canvas's sketch."""

    def __init__(self, canvas: SketchCanvas) -> None:
        super().__init__(canvas)
        self.canvas = canvas
        #: Text id to the key it was worked out for and its outline (sketch mm), or None
        #: when it could not be laid out.
        self.shown: dict[str, tuple[str, QPainterPath | None]] = {}
        #: The values of ``{name}`` fields in text (TR54); the main window sets it.
        self.field_values: Callable[[Sketch], dict[str, Any]] | None = None
        self._job: OutlineJob | None = None

    def filled_in(self) -> list[SketchText]:
        """The text items as they show: with the values of their ``{name}`` fields."""
        from fdcad.core.sketch.text_fields import expand, has_fields

        sketch = self.canvas.edit.sketch
        if self.field_values is None or not has_fields(sketch.texts):
            return list(sketch.texts)
        values = self.field_values(sketch)
        return [dataclasses.replace(t, text=expand(t.text, values)) for t in sketch.texts]

    def _items(self) -> dict[str, tuple[str, Sketch]]:
        sketch = self.canvas.edit.sketch
        return {t.id: (outline_key(t, sketch), followed(t, sketch)) for t in self.filled_in()}

    def refresh(self) -> None:
        """Start working out the outlines that are missing or out of date. One job runs at
        a time; a change while it runs is picked up when it is done."""
        if not self.canvas.edit.sketch.texts:
            self.shown = {}
            return
        if self._job is not None:
            return
        items = self._items()
        self.shown = {tid: old for tid, old in self.shown.items() if tid in items}
        stale = {
            tid: item
            for tid, item in items.items()
            if tid not in self.shown or self.shown[tid][0] != item[0]
        }
        if stale:
            self._job = OutlineJob(stale)
            self._job.signals.done.connect(self._done)
            start_job(QThreadPool.globalInstance(), self._job)

    def _done(self, found: dict[str, tuple[str, QPainterPath | str]]) -> None:
        replaced = self._job.replaced if self._job is not None else {}
        self._job = None
        # The sketch may have changed since the job started: take only what still fits it.
        now = self._items()
        found = {t: item for t, item in found.items() if t in now and now[t][0] == item[0]}
        first = bool(found) and not self.shown
        lost = any(path is None for _key, path in self.shown.values())
        for tid, (key, result) in found.items():
            failed = isinstance(result, str)
            self.shown[tid] = (key, None if failed else result)  # type: ignore[assignment]
            if failed:
                self.canvas.status_message.emit(tool_text.TEXT_FAILED.format(id=tid, why=result))
        if lost and all(path is not None for _key, path in self.shown.values()):
            self.canvas.status_message.emit(strings.READY)  # the message is out of date
        for tid, (font, used) in replaced.items():
            if tid in found:
                note = tool_text.TEXT_FONT_REPLACED.format(id=tid, font=font, used=used)
                self.canvas.status_message.emit(note)
        if first:
            self.canvas.text_arrived()
        self.canvas.update()  # painting asks for what changed meanwhile

    def bounds(self) -> QRectF:
        """The box round every outline in sketch millimetres; empty without text."""
        box = QRectF()
        for _key, path in self.shown.values():
            if path is not None:
                box = box.united(path.boundingRect())
        return box

    def paint(self, painter: QPainter) -> None:
        """Draw the outlines, lightly filled so letters and holes read as such."""
        self.refresh()
        paths = [path for _key, path in self.shown.values() if path is not None]
        if not paths:
            return
        canvas = self.canvas
        origin, k = canvas.to_screen((0.0, 0.0)), canvas.scale * (-1.0 if canvas.turned else 1.0)
        color = QColor(canvas.palette_colors.sketch_full)
        pen = QPen(color, 1.4 * canvas.line_scale)
        pen.setCosmetic(True)  # as wide on screen at every zoom
        fill = QColor(color)
        fill.setAlpha(28)
        painter.save()
        painter.setTransform(QTransform(k, 0.0, 0.0, -k, origin.x(), origin.y()), combine=True)
        painter.setPen(pen)
        painter.setBrush(fill)
        for path in paths:
            painter.drawPath(path)
        painter.restore()
        painter.setBrush(Qt.BrushStyle.NoBrush)
