"""Colourful themes share the icon drawings and keep every line readable (D2907)."""

import re
import runpy
from pathlib import Path

import pytest
from PySide6.QtCore import QByteArray
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from fdcad.ui import icons
from fdcad.ui.preferences.settings import Theme
from fdcad.ui.themes import contrast, style, theme


def test_all_icons_have_one_explicit_family() -> None:
    from fdcad.ui.icons.colour import FAMILIES

    names = [name for group in FAMILIES.values() for name in group]
    assert sorted(names) == sorted(icons.listed_names())
    tool = Path(__file__).resolve().parents[2] / "tools/icon_duotone.py"
    assert FAMILIES["cut"] == runpy.run_path(str(tool))["CUT"]
    assert {"feature.extrude", "feature.revolve", "feature.base_pad"} <= FAMILIES["add"]
    assert {"feature.deform_point", "feature.table_pattern", "feature.fillet"} <= FAMILIES["modify"]
    assert {"feature.coord_system", "feature.ref_plane"} <= FAMILIES["reference"]
    assert "evaluate.measure" in FAMILIES["inspect"]
    assert "sketch.line" in FAMILIES["draw"]
    assert "file.save" in FAMILIES["file"]


def test_screenshot_placeholder_without_a_family(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """screenshot_tabs can supply a placeholder even for a command without artwork."""
    monkeypatch.setattr(icons, "ICON_DIR", tmp_path)
    icons.icon_path("placeholder").write_text(
        '<svg><path stroke="#ACCENT"/></svg>', encoding="utf-8"
    )
    for choice in (Theme.COLOUR_LIGHT, Theme.COLOUR_DARK):
        assert theme.scheme_for(choice)[1].accent in (
            icons.themed_text("placeholder", choice) or ""
        )


def test_families_do_not_rely_on_hue_alone() -> None:
    """Removing inks and tints must not leave one drawing for two different jobs."""
    from fdcad.ui.icons.colour import FAMILIES

    drawings: dict[str, str] = {}
    for family, names in FAMILIES.items():
        for name in names:
            svg = icons.icon_path(name).read_text(encoding="utf-8")
            shape = re.sub(r' (?:fill|stroke|fill-opacity)="[^"]+"', "", svg)
            assert drawings.setdefault(shape, family) == family, name


@pytest.mark.parametrize("value", ["colour_light", "colour_dark"])
def test_colourful_icons(value: str, qapp: QApplication) -> None:
    choice = Theme(value)
    p, c, dark = theme.scheme_for(choice)
    from fdcad.ui.icons.colour import RAMPS

    backgrounds = [
        c.window,
        c.surface,
        c.field,
        c.raised,
        c.selected,
        c.hover,
        c.pressed,
        c.hint,
        p.viewport_top,
    ]
    for line in [ramp[dark][0] for ramp in RAMPS.values()] + [c.danger, p.state_warning]:
        for fill in backgrounds:
            assert contrast.ratio(line, fill) >= contrast.MARK, (line, fill)
    assert (
        contrast.lightness(RAMPS["green"][dark][2]) - contrast.lightness(RAMPS["red"][dark][2]) >= 5
    )
    for name in icons.listed_names():
        text = icons.themed_text(name, choice)
        assert text and QSvgRenderer(QByteArray(text.encode())).isValid(), name
        assert not any(token in text for token in icons.colours(choice)), name
        for mode, colour in (("plain", c.text), ("disabled", icons.disabled_colour(choice))):
            one = icons.themed_text(
                name, choice, plain=mode == "plain", disabled=mode == "disabled"
            )
            assert set(re.findall("#[0-9A-Fa-f]{6}", one or "")) == {colour}
    cut = icons.themed_text("feature.extruded_cut", choice) or ""
    assert all(tone in cut for tone in RAMPS["sky"][dark])
    assert c.cut in cut and RAMPS["red"][dark][2] in cut
    assert RAMPS["green"][dark][2] in (icons.themed_text("feature.extrude", choice) or "")


@pytest.mark.parametrize("value", ["colour_light", "colour_dark"])
def test_colourful_tabs_and_hints(value: str, qapp: QApplication) -> None:
    p, c, dark = theme.scheme_for(Theme(value))
    sheet = style.stylesheet(c, p, qapp.font())
    assert 35 <= contrast.hue(c.selected) <= 50
    assert 200 <= contrast.hue(c.hint) <= 230
    assert contrast.ratio(c.text, c.hint) >= contrast.BODY
    assert contrast.ratio(c.accent, c.hint) >= contrast.TEXT
    assert f"background: {c.hint}" in sheet.split("QLabel#panel_hint {")[1].split("}")[0]
    for tab in ("command_tab_widget", "document_tabs", "left_tabs"):
        rule = sheet.split(f"QTabWidget#{tab} > QTabBar::tab:selected {{")[1].split("}")[0]
        assert f"background: {c.selected}" in rule
    safe = theme.colour_safe(p, dark)
    assert not [x for x in contrast.open_pairs(safe, c, dark) if x.value < x.minimum]


@pytest.mark.parametrize("choice", [Theme.COLOUR_LIGHT, Theme.COLOUR_DARK])
def test_family_solids_and_gold(choice: Theme) -> None:
    from fdcad.ui.icons.colour import FAMILIES, recolour

    p, c, dark = theme.scheme_for(choice)
    assert c.selected == ("#FFE469", "#543600")[dark]
    assert c.window == ("#C4E1FF", "#0F1E45")[dark]
    assert (p.viewport_top, p.viewport_bottom) == (("#EAF4FF", "#7ACCE6"), ("#1D42AB", "#0B1430"))[
        dark
    ]
    sample = (
        '<svg><path fill="currentColor" fill-opacity="0.12"/>'
        '<path fill="#ACCENT" fill-opacity="0.2"/></svg>'
    )
    expected = {
        "add": ("#FFC629", "#33CC5C", "#FFC21F", "#2FD65F"),
        "cut": ("#5FAEFF", "#FF5A45", "#4DA3FF", "#FF5F4A"),
        "modify": ("#1CC7BF", "#FF8A1F", "#1FCFC6", "#FF8F2B"),
        "reference": ("#B06BFF", "#FF5CAB", "#AE68FF", "#FF62AF"),
        "inspect": ("#33CC5C", "#B06BFF", "#2FD65F", "#AE68FF"),
        "draw": ("#FF5CAB", "#FF8A1F", "#FF62AF", "#FF8F2B"),
        "file": ("#FF8A1F", "#5FAEFF", "#FF8F2B", "#4DA3FF"),
    }
    assert expected.keys() == FAMILIES.keys()
    for family, tones in expected.items():
        svg = recolour(family, sample, dark, icons.colours(choice))
        assert re.findall("#[0-9A-F]{6}", svg) == list(tones[2 * dark : 2 * dark + 2])
