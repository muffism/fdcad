"""The original icon set (PHASE1_CORRECTIONS C5): names, files and theme colours."""

from __future__ import annotations

import itertools
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PySide6.QtCore import QByteArray, QSize
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

from fdcad.ui import icons
from fdcad.ui.input.commands import COMMANDS

SRC = Path(icons.__file__).parents[2]
#: Commands that never show as a button, so they need no icon.
NO_ICON = {
    "tree.top",
    "tree.bottom",
    "ui.next_tab",
    "ui.previous_tab",
    "ui.next_part",
    "ui.previous_part",
    "ui.confirm_corner",
}


def test_names_are_unique_and_match_the_files() -> None:
    names = icons.listed_names()
    assert len(names) == len(set(names))
    files = {p.stem for p in icons.ICON_DIR.glob("*.svg")}
    assert set(names) == files


@pytest.mark.parametrize("name", icons.listed_names())
def test_every_listed_icon_parses(name: str, qapp: object) -> None:
    path = icons.icon_path(name)
    root = ET.parse(path).getroot()
    assert root.get("viewBox") == "0 0 24 24"
    for dark in (False, True):
        text = icons.svg_text(name, dark)
        assert text is not None
        assert "#ACCENT" not in text and "currentColor" not in text
        assert QSvgRenderer(QByteArray(text.encode("utf-8"))).isValid()


def test_icon_calls_in_src_use_listed_names() -> None:
    listed = set(icons.listed_names())
    pattern = re.compile(r"""\bicon\(\s*["']([^"']+)["']""")
    used: dict[str, str] = {}
    for path in SRC.rglob("*.py"):
        for name in pattern.findall(path.read_text(encoding="utf-8")):
            used[name] = str(path)
    assert used, "no icon() calls found"
    missing = {n: p for n, p in used.items() if n not in listed}
    assert not missing


def test_every_visible_command_has_an_icon() -> None:
    listed = set(icons.listed_names())
    missing = [c.id for c in COMMANDS if c.id not in listed and c.id not in NO_ICON]
    assert not missing


def _ids(item: Any) -> Iterator[str]:
    """Every command id in a tab layout, however deep its dropdowns nest."""
    if isinstance(item, str):
        yield item
    else:
        for part in item:
            yield from _ids(part)


def test_every_command_of_a_tab_has_an_icon_in_each_set() -> None:
    """D3060: the line set and both drawn sets, so no theme shows a gap or a mix."""
    from fdcad.ui.command_tabs import tabs
    from fdcad.ui.node_editor.install import GRAPH_GROUPS
    from fdcad.ui.sheet_metal.flow import SHEET_GROUPS

    layouts = {name: getattr(tabs, name) for name in dir(tabs) if name.endswith("_GROUPS")}
    layouts |= {"GRAPH_GROUPS": GRAPH_GROUPS, "SHEET_GROUPS": SHEET_GROUPS}
    assert {"FEATURE_GROUPS", "SKETCH_GROUPS", "BODIES_GROUPS", "PRINT_GROUPS"} <= set(layouts)
    missing = []
    for name, groups in layouts.items():
        for _title, large, columns in groups:
            for cid in _ids([large, columns]):
                for folder in ("", "modern", "classic"):
                    if not (icons.ICON_DIR / folder / f"{cid}.svg").is_file():
                        missing.append((name, cid, folder or "line"))
    assert not missing


def test_every_feature_type_has_its_own_picture() -> None:
    """D3060: Push Pull and five more showed a plain body in the tree and nothing in
    the title of their panel."""
    from fdcad.core.document.model import Feature
    from fdcad.core.features import REGISTRY
    from fdcad.ui.property_panel.panel import feature_icon_name
    from fdcad.ui.tree.row_icons import icon_name

    listed = set(icons.listed_names())
    for ftype in REGISTRY:
        feature = Feature(id="f1", type=ftype, name="F", params={"operation": "boss"})
        assert icon_name(feature) in listed - {"tree.body"}, ftype
        assert feature_icon_name(feature) in listed, ftype


@pytest.mark.parametrize("key", ["replace_face", "push_pull", "split_line", "parting_line"])
def test_the_tools_of_the_face_menu_show_their_icon(key: str) -> None:
    from fdcad.ui.menu_icons import icon_name

    assert icon_name(key) == f"feature.{key}"


@pytest.mark.parametrize("folder", ["modern", "classic"])
def test_no_drawing_is_used_twice(folder: str) -> None:
    """D3061: a borrowed drawing says the wrong thing about one of its two names."""
    seen: dict[bytes, str] = {}
    for path in sorted((icons.ICON_DIR / folder).glob("*.svg")):
        other = seen.setdefault(path.read_bytes(), path.stem)
        assert other == path.stem, f"{path.stem} is a copy of {other}"


def _small(path: Path) -> np.ndarray:
    """The drawing at 20 px on a light panel, as rows of blue, green and red."""
    image = QImage(QSize(20, 20), QImage.Format.Format_RGB32)
    image.fill(0xF1F4F8)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(path)).render(painter)
    painter.end()
    return np.array(image.constBits(), np.uint8).reshape(20, 20, 4)[:, :, :3].astype(float)


#: Mean difference of the drawn pixels, of 255. Zoom In and Zoom to Selection had 7.
APART = 9.0


@pytest.mark.parametrize("folder", ["modern", "classic"])
def test_commands_of_one_menu_can_be_told_apart(folder: str, qapp: object) -> None:
    """D3061: at the size of a small tool, no two commands of a menu look alike."""
    groups: dict[str, list[str]] = {}
    for command in COMMANDS:
        if command.id not in NO_ICON:
            groups.setdefault(command.group, []).append(command.id)
    panel = np.array([0xF8, 0xF4, 0xF1], float)
    alike = []
    for ids in groups.values():
        drawn = {cid: _small(icons.ICON_DIR / folder / f"{cid}.svg") for cid in ids}
        inked = {cid: np.abs(a - panel).mean(axis=2) > 12 for cid, a in drawn.items()}
        for a, b in itertools.combinations(ids, 2):
            gap = np.abs(drawn[a] - drawn[b]).mean(axis=2)[inked[a] | inked[b]].mean()
            if gap < APART:
                alike.append((a, b, round(float(gap), 1)))
    assert not alike


def test_every_relation_has_an_icon() -> None:
    from fdcad.ui import strings

    listed = set(icons.listed_names())
    assert {f"relation.{r}" for r in strings.RELATION_NAMES} <= listed


def test_icons_follow_the_theme(qapp: object) -> None:
    light = icons.svg_text("sketch.line", dark=False)
    dark = icons.svg_text("sketch.line", dark=True)
    assert light is not None and dark is not None
    assert icons.ACCENT[False] in light and icons.ACCENT[True] in dark
    icons.clear_cache()
    assert not icons.icon("sketch.line").isNull()
    assert icons.icon("no.such.icon").isNull()


def test_icons_render_only_the_sizes_asked_for(qapp: object) -> None:
    """Icons draw on demand (startup memory budget, PLAN 11), sharp at scale 2, dim when off."""
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QIcon

    text = icons.svg_text("sketch.line", dark=False)
    assert text is not None
    engine = icons.SvgIconEngine(QByteArray(text.encode("utf-8")))
    assert engine.pixmaps == {}
    normal = engine.scaledPixmap(QSize(24, 24), QIcon.Mode.Normal, QIcon.State.Off, 2.0)
    assert normal.size() == QSize(48, 48) and normal.devicePixelRatio() == 2.0
    assert len(engine.pixmaps) == 1
    engine.scaledPixmap(QSize(24, 24), QIcon.Mode.Normal, QIcon.State.Off, 2.0)
    assert len(engine.pixmaps) == 1  # kept, not drawn again
    off = engine.pixmap(QSize(24, 24), QIcon.Mode.Disabled, QIcon.State.Off)
    on = engine.pixmap(QSize(24, 24), QIcon.Mode.Normal, QIcon.State.Off)
    assert off.toImage() != on.toImage()
    assert not icons.icon("sketch.line").pixmap(16).isNull()
