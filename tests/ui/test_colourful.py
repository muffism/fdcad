"""The Colourful themes: drawn icon sets, gold tabs and blue hints (D2907, D2908)."""

import re
from pathlib import Path

import pytest
from PySide6.QtCore import QByteArray, QSize
from PySide6.QtGui import QIcon
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from fdcad.ui import icons
from fdcad.ui.icons.art import SETS
from fdcad.ui.preferences.settings import Theme
from fdcad.ui.themes import contrast, style, theme

SET_NAMES = sorted(set(SETS.values()))


@pytest.mark.parametrize("folder", SET_NAMES)
def test_each_set_is_complete_and_draws(folder: str, qapp: QApplication) -> None:
    """A missing or broken drawing would mix two styles on one toolbar."""
    files = {p.stem: p for p in (icons.ICON_DIR / folder).glob("*.svg")}
    assert sorted(files) == sorted(icons.listed_names())
    for name, path in files.items():
        text = path.read_text(encoding="utf-8")
        assert QSvgRenderer(QByteArray(text.encode())).isValid(), name
        # Qt's SVG renderer skips these, and a drawing never loads anything.
        assert not re.search(r"<(filter|mask|clipPath|image|script|style)|href", text), name
        colours = re.findall(r'(?:fill|stroke|stop-color)="([^"]+)"', text)
        assert all(re.fullmatch(r"#[0-9A-Fa-f]{6}|none|url\(#\w+\)", c) for c in colours), name


def test_light_and_dark_partners_share_a_set() -> None:
    assert SETS[Theme.COLOUR_LIGHT] == SETS[Theme.COLOUR_DARK] == "modern"
    assert SETS[Theme.COLOUR_CLASSIC_LIGHT] == SETS[Theme.COLOUR_CLASSIC_DARK] == "classic"
    assert theme.SCHEMES[Theme.COLOUR_CLASSIC_LIGHT] == theme.SCHEMES[Theme.COLOUR_LIGHT]
    assert theme.SCHEMES[Theme.COLOUR_CLASSIC_DARK] == theme.SCHEMES[Theme.COLOUR_DARK]
    drawn = {icons.themed_text("feature.extrude", t) for t in theme.SCHEMES}
    assert len(drawn) == 4 + 2  # four line icon themes and two drawn sets


def test_icon_without_a_drawing_uses_the_line_icon(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(icons, "ICON_DIR", tmp_path)
    icons.icon_path("placeholder").write_text(
        '<svg><path stroke="#ACCENT"/></svg>', encoding="utf-8"
    )
    for choice in SETS:
        accent = theme.scheme_for(choice)[1].accent
        assert accent in (icons.themed_text("placeholder", choice) or "")


@pytest.mark.parametrize("choice", list(SETS))
def test_disabled_and_plain_icons_keep_the_shape_without_colour(
    choice: Theme, qapp: QApplication
) -> None:
    chrome = theme.scheme_for(choice)[1]
    normal = icons.themed_text("feature.fillet", choice) or ""
    for ink, other in (
        (icons.disabled_colour(choice), icons.themed_text("feature.fillet", choice, disabled=True)),
        (chrome.text, icons.themed_text("feature.fillet", choice, plain=True)),
    ):
        assert other and other != normal
        assert re.sub("#[0-9A-Fa-f]{6}", "", other) == re.sub("#[0-9A-Fa-f]{6}", "", normal)
        spans = [sorted(v) for v in zip(_rgb(ink), _rgb(chrome.raised), strict=True)]
        for colour in set(re.findall("#[0-9A-Fa-f]{6}", other)):
            assert all(a <= v <= b for v, (a, b) in zip(_rgb(colour), spans, strict=True))


def _rgb(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


@pytest.mark.parametrize("choice", list(SETS))
def test_status_marks_keep_their_meaning(choice: Theme, qapp: QApplication) -> None:
    """Red error, yellow warning, green OK and red cancel in every drawn set."""
    hues = {
        "tree.error_mark": (340, 20),
        "corner.cancel": (340, 20),
        "tree.warning_mark": (35, 65),
        "corner.ok": (90, 170),
    }
    for name, (low, high) in hues.items():
        image = icons._icon(name, choice).pixmap(QSize(48, 48), QIcon.Mode.Normal).toImage()
        seen = [image.pixelColor(x, y) for x in range(48) for y in range(48)]
        strong = [c.hue() for c in seen if c.alpha() > 200 and c.saturation() > 120]
        good = [h for h in strong if (low <= h <= high if low < high else h >= low or h <= high)]
        assert len(good) > 0.7 * len(strong) > 0, name


@pytest.mark.parametrize("value", ["colour_light", "colour_dark"])
def test_colourful_tabs_and_hints(value: str, qapp: QApplication) -> None:
    p, c, dark = theme.scheme_for(Theme(value))
    sheet = style.stylesheet(c, p, qapp.font())
    assert 35 <= contrast.hue(c.selected) <= 50
    assert 200 <= contrast.hue(c.hint) <= 230
    assert 200 <= contrast.hue(p.viewport_bottom) <= 230  # blue, not turquoise
    assert contrast.ratio(c.text, c.hint) >= contrast.BODY
    assert contrast.ratio(c.accent, c.hint) >= contrast.TEXT
    assert f"background: {c.hint}" in sheet.split("QLabel#panel_hint {")[1].split("}")[0]
    for tab in ("command_tab_widget", "document_tabs", "left_tabs"):
        rule = sheet.split(f"QTabWidget#{tab} > QTabBar::tab:selected {{")[1].split("}")[0]
        assert f"background: {c.selected}" in rule
    safe = theme.colour_safe(p, dark)
    assert not [x for x in contrast.open_pairs(safe, c, dark) if x.value < x.minimum]
