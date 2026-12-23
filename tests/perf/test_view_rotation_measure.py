"""Rotation timing checks that need no graphics card (D2888)."""

import csv
from pathlib import Path

import pytest
from tools import view_rotation_measure as measure


def test_rotation_cases_and_arguments() -> None:
    assert measure.PARTS == ("enclosure", "nut_and_bolt", "generated_200")
    for part in measure.PARTS:
        assert (measure.ROOT / "samples" / f"{part}.fdprt").is_file()
    assert measure.STYLES == ("shaded_edges", "wireframe", "hidden_lines", "hidden_lines_visible")
    assert measure.parse_args([]).frames == 120
    assert measure.parse_args(["--frames", "20"]).frames == 20
    with pytest.raises(SystemExit):
        measure.parse_args(["--frames", "0"])


def test_rotation_table(tmp_path: Path) -> None:
    path = tmp_path / "frames.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(measure.HEADER)
        for phase in ("rotation", "rest"):
            measure.write_row(
                writer,
                "enclosure",
                "wireframe",
                phase,
                list(range(20, 0, -1)),
                {"GLdevice": "card, one", "Viewport": "800x600"},
            )
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert [row["phase"] for row in rows] == ["rotation", "rest"]
    assert rows[0] == dict(
        part="enclosure",
        style="wireframe",
        phase="rotation",
        frames="20",
        median_ms="10.50",
        p95_ms="19.00",
        fps="95.24",
        card="card, one",
        viewport="800x600",
    )


def test_offscreen_skips_rotation(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    assert measure.main([]) == 0
    assert "Skipped" in capsys.readouterr().out


def test_drag_releases_before_rest(qapp: object) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QWidget

    events: list[str] = []

    class Probe(QWidget):
        _drag: str | None = None

        def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            if event.button() == Qt.MouseButton.MiddleButton:
                self._drag = "rotate"

        def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            if event.buttons() == Qt.MouseButton.MiddleButton and self._drag:
                events.append(self._drag)

        def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
            self._drag = None
            events.append("release")

        def redraw(self) -> None:
            events.append("rest")

    rotation, rest = measure._measure(Probe(), 5)
    assert len(rotation) == len(rest) == 5
    count = measure.WARMUP + 5
    assert events == ["rotate"] * count + ["release"] + ["rest"] * count
