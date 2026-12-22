"""The Professional, Kiddo and Classic themes: drawn icon sets and their own chrome
(D2907, D2908, D2947)."""

import colorsys
import re
from pathlib import Path

import pytest
from PySide6.QtCore import QByteArray, QSize
from PySide6.QtGui import QIcon
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication, QTreeWidget, QTreeWidgetItem

from fdcad.ui import icons
from fdcad.ui.icons.art import SETS, professional
from fdcad.ui.preferences.settings import Theme
from fdcad.ui.themes import contrast, states, style, theme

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
    # Four line icon themes, two drawn sets and the modern set in muted colours.
    assert len(drawn) == 4 + 2 + 1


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


def _strength(colour: str) -> float:
    return colorsys.rgb_to_hls(*(v / 255 for v in _rgb(colour)))[2]


def test_professional_icons_are_the_modern_ones_in_quiet_colours() -> None:
    """D2947: same shapes, the part in steel, and no candy colours."""
    assert SETS[Theme.PRO_LIGHT] == SETS[Theme.PRO_DARK] == "modern"
    for name in icons.listed_names():
        bright = icons.themed_text(name, Theme.COLOUR_LIGHT) or ""
        quiet = icons.themed_text(name, Theme.PRO_LIGHT) or ""
        assert quiet == icons.themed_text(name, Theme.PRO_DARK)
        shape = r'#[0-9A-Fa-f]{6}|stop-opacity="[^"]*"'
        assert re.sub(shape, "", quiet) == re.sub(shape, "", bright), name
        for colour in set(re.findall("#[0-9A-Fa-f]{6}", quiet)):
            assert _strength(colour) <= 0.72, (name, colour)
    assert _strength(professional("#6BA3FF")) < 0.2  # the part itself
    assert _strength(professional("#14B981")) > 0.4  # what the tool adds


def test_the_indent_of_a_selected_row_has_the_row_colour(qapp: QApplication) -> None:
    """The space left of a selected tree row was a block in the full accent colour."""
    kept = theme.current()
    try:
        for choice in (Theme.PRO_LIGHT, Theme.PRO_DARK, Theme.LIGHT):
            theme.apply_theme(qapp, choice)
            tree = QTreeWidget()
            tree.setHeaderHidden(True)
            top = QTreeWidgetItem(tree, ["Extrude 1"])
            row = QTreeWidgetItem(top, ["Sketch 1"])
            tree.expandAll()
            tree.resize(300, 200)
            tree.setCurrentItem(row)
            tree.show()
            qapp.processEvents()
            y = tree.visualItemRect(row).center().y()
            seen = tree.viewport().grab().toImage().pixelColor(3, y).name().upper()
            assert seen == theme.chrome().selected, choice
    finally:
        theme.apply_theme(qapp, kept)


def test_professional_chrome_is_quiet_and_crisp(qapp: QApplication) -> None:
    """D2947: neutral panels, small corners, and readable text on the dark top bar."""
    for choice in (Theme.PRO_LIGHT, Theme.PRO_DARK):
        p, c, dark = theme.scheme_for(choice)
        for fill in (c.window, c.surface, c.raised):
            assert max(_rgb(fill)) - min(_rgb(fill)) <= 16
        assert states.radii(4, c.crisp) == (3, 4) < states.radii(4)
        safe = theme.colour_safe(p, dark)
        for view in (p, safe):
            assert not contrast.failures(view, c, dark)
            assert not [x for x in contrast.open_pairs(view, c, dark) if x.value < x.minimum]
        sheet = style.stylesheet(c, p, qapp.font())
        bar = c.header or c.window
        assert sheet.rsplit("QMenuBar { background: ", 1)[1].startswith(bar)
    c = theme.scheme_for(Theme.PRO_LIGHT)[1]
    assert contrast.ratio(c.on_header, c.header) >= contrast.BODY
    assert contrast.ratio(c.on_header, c.header_hover) >= contrast.BODY


@pytest.mark.parametrize("value", ["colour_light", "colour_dark"])
def test_kiddo_tabs_and_hints(value: str, qapp: QApplication) -> None:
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
