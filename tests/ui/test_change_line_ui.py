"""The status bar's result line (TR290, D878)."""

from __future__ import annotations

from types import SimpleNamespace

from fdcad.core.rebuild.change_line import Change
from fdcad.core.units import UnitSystem
from fdcad.ui.main_window.window import change_text


def _tab(units: UnitSystem) -> object:
    return SimpleNamespace(session=SimpleNamespace(document=SimpleNamespace(units=units)))


def test_line_in_part_units() -> None:
    report = SimpleNamespace(change=Change("Cut 2", 0.0, 2400.0, 3))
    assert change_text(report, _tab(UnitSystem.MM)) == "Cut 2 removed 2.4 cm3, 3 more faces."  # type: ignore[arg-type]
    report = SimpleNamespace(change=Change("Boss 1", 16387.064, 0.0, -2))
    assert change_text(report, _tab(UnitSystem.IN)) == "Boss 1 added 1 in3, 2 fewer faces."  # type: ignore[arg-type]
    report = SimpleNamespace(change=Change("Fillet 1", 0.0, 0.0, 0))
    assert "did not change" in change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
    assert change_text(SimpleNamespace(change=None), _tab(UnitSystem.MM)) == ""  # type: ignore[arg-type]


def test_large_and_small_amounts_have_no_power_of_ten() -> None:
    """A 300 by 120 by 30 mm block "added 1.08e+03 cm3"."""
    for added, shown in (
        (1080000.0, "1080"),
        (10799665.0, "10800"),
        (99500.0, "99.5"),
        (0.05, "0.00005"),
    ):
        report = SimpleNamespace(change=Change("Block", added, 0.0, 6))
        line = change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
        assert line == f"Block added {shown} cm3, 6 more faces."


def test_a_failed_feature_is_not_called_built() -> None:
    """D1041: the owner's Fillet 2 failed and the line read "built; the solid did not change"."""
    report = SimpleNamespace(change=Change("Fillet 2", 0.0, 0.0, 0, failed=True))
    line = change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
    assert line.startswith("Fillet 2 failed.") and "unchanged" not in line
    assert "built" not in line and "Open the Errors tab" in line


def test_a_change_of_faces_or_bodies_alone_reads_as_a_sentence() -> None:
    """It read "Split 1 9 more faces." and "Combine 1 1 fewer faces."."""
    report = SimpleNamespace(change=Change("Split 1", 0.0, 0.0, 9, bodies=2), results={})
    line = change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
    assert line == "Split 1 changed the part: 9 more faces, now 2 bodies."
    report = SimpleNamespace(change=Change("Combine 1", 0.0, 0.0, -1, bodies=1), results={})
    line = change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
    assert line == "Combine 1 changed the part: 1 fewer face, now 1 body."


def test_the_flat_pattern_says_its_size() -> None:
    """It read "Flat Pattern built; the solid did not change."."""
    from fdcad.core.features.sheetmetal.flat_pattern import FlatResult

    change = Change("Flat Pattern", 0.0, 0.0, 0, fid="f9")
    report = SimpleNamespace(change=change, results={"f9": FlatResult(None, size=(100.0, 60.0))})
    line = change_text(report, _tab(UnitSystem.MM))  # type: ignore[arg-type]
    assert line == "Flat Pattern: the flat size is 100.00 mm x 60.00 mm."
