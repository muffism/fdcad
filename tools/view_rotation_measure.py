"""Measure middle drag and stationary redraw times on a real screen (D2888).

    uv run python -m tools.view_rotation_measure [--frames 120]

Leave the window visible and the mouse still. Each style starts from the same camera.
The driver is asked to turn off frame lock. Times cover one synchronous mouse move
or redraw, excluding event pumping, setup, warmup and the release itself. At rest
the camera stays fixed and we request a full redraw for every sample.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import statistics
import tempfile
import time
from pathlib import Path
from typing import Any

from tools.view_smoothing_measure import ROOT, _graphics, unlock_frame_rate

PARTS = ("enclosure", "nut_and_bolt", "generated_200")
STYLES = ("shaded_edges", "wireframe", "hidden_lines", "hidden_lines_visible")
OUTPUT = ROOT / ".codex-review" / "pkg09" / "frames.csv"
HEADER = ("part", "style", "phase", "frames", "median_ms", "p95_ms", "fps", "card", "viewport")
WARMUP = 12


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Read the frame count for each phase of each case."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=120)
    args = parser.parse_args(argv)
    if args.frames < 1:
        parser.error("--frames must be positive")
    return args


def write_row(
    writer: Any, part: str, style: str, phase: str, times: list[float], info: dict[str, str]
) -> None:
    """Summarise milliseconds using nearest rank p95 and frames per second of drawing."""
    count = len(times)
    p95 = sorted(times)[math.ceil(0.95 * count) - 1]
    writer.writerow(
        [
            part,
            style,
            phase,
            count,
            f"{statistics.median(times):.2f}",
            f"{p95:.2f}",
            f"{1000 * count / sum(times):.2f}",
            info.get("GLdevice", ""),
            info.get("Viewport", ""),
        ]
    )


def _measure(viewport: Any, frames: int) -> tuple[list[float], list[float]]:
    from PySide6.QtCore import QEvent, QEventLoop, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    middle = Qt.MouseButton.MiddleButton
    none = Qt.MouseButton.NoButton
    start = QPointF(viewport.rect().center())
    # Sweep back and forth for long runs. Each step moves two pixels across and one down
    # (or the reverse). Stay clear of the press point so release never sets a turn centre.
    steps = min(120, viewport.width() // 5 - WARMUP, viewport.height() // 3 - WARMUP)
    if steps < 1:
        raise RuntimeError("The view is too small for a middle drag")

    def mouse(kind: QEvent.Type, pos: QPointF) -> QMouseEvent:
        button = none if kind == QEvent.Type.MouseMove else middle
        held = none if kind == QEvent.Type.MouseButtonRelease else middle
        return QMouseEvent(kind, pos, viewport.mapToGlobal(pos), button, held, Qt.NoModifier)

    rotation, rest = [], []
    pos = start
    QApplication.sendEvent(viewport, mouse(QEvent.Type.MouseButtonPress, start))
    try:
        if viewport._drag != "rotate":
            raise RuntimeError("Middle drag did not start rotation")
        for i in range(1, WARMUP + frames + 1):
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
            step = i if i <= WARMUP else WARMUP + steps - abs((i - WARMUP) % (2 * steps) - steps)
            pos = start + QPointF(2 * step, step)
            move = mouse(QEvent.Type.MouseMove, pos)
            begin = time.perf_counter_ns()
            # Rotation already draws the frame. A second Redraw would count it twice.
            QApplication.sendEvent(viewport, move)
            rotation.append((time.perf_counter_ns() - begin) / 1e6)
    finally:
        QApplication.sendEvent(viewport, mouse(QEvent.Type.MouseButtonRelease, pos))

    for _ in range(WARMUP + frames):
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        begin = time.perf_counter_ns()
        viewport.redraw()
        rest.append((time.perf_counter_ns() - begin) / 1e6)
    return rotation[WARMUP:], rest[WARMUP:]


def _run(frames: int) -> None:
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from fdcad.ui.main_window.window import MainWindow

    unlock_frame_rate()
    app = QApplication([])
    window = MainWindow()
    window.resize(1440, 900)
    window.show()
    try:
        window.finish_setup()
        with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            for part in PARTS:
                print(f"Opening {part}", flush=True)
                window.open_path(ROOT / "samples" / f"{part}.fdprt")
                tab = window.current
                if tab is None or not tab.session.wait(300000):
                    raise RuntimeError(f"Could not finish opening {part}")
                QTest.qWait(500)
                report = tab.session.report
                viewport = tab.viewport
                if (
                    tab.session.is_rebuilding
                    or report is None
                    or report.cancelled
                    or report.failed_at
                    or viewport._view is None
                    or viewport._part is None
                ):
                    raise RuntimeError(f"No complete 3D view for {part}")
                camera = viewport.camera_pose()
                info = _graphics(viewport._view)
                for style in STYLES:
                    print(f"  {style}", flush=True)
                    viewport.restore_pose(camera)
                    viewport.set_style(style)
                    before = viewport.eye_up()
                    rotation, rest = _measure(viewport, frames)
                    if viewport.eye_up() == before:
                        raise RuntimeError(f"The view did not turn for {part} in {style}")
                    write_row(writer, part, style, "rotation", rotation, info)
                    write_row(writer, part, style, "rest", rest, info)
                    stream.flush()
                window.close_tab(window.tabs.currentIndex(), ask=False)
                app.processEvents()
    finally:
        if window.current is not None:
            window.close_tab(window.tabs.currentIndex(), ask=False)
        window.close()


def main(argv: list[str] | None = None) -> int:
    """Run the comparison in private data and cache directories."""
    args = parse_args(argv)
    if os.environ.get("QT_QPA_PLATFORM", "").split(":")[0].lower() in ("offscreen", "minimal"):
        print("Skipped rotation measurements. Run on a real screen with QT_QPA_PLATFORM unset.")
        return 0
    from fdcad import portable

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as folder:
        # Use portable preferences too, including stores opened outside MainWindow.
        os.environ.pop("FDCAD_CACHE_DIR", None)
        os.environ.pop("FDCAD_DATA_DIR", None)
        if portable.enable(executable=Path(folder) / "measure-portable.exe", frozen=True) is None:
            raise RuntimeError("Could not create private measurement folders")
        _run(args.frames)
    print(OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
