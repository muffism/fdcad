"""Regeneration and small command marks in the Modern and Classic sets."""

from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2] / "src/fdcad/ui/icons"


@pytest.mark.parametrize("style", ["modern", "classic"])
def test_redraw(style: str) -> None:
    """Cover shared paths, finish-specific drawings, offsets and tree marks."""
    from tools.icon_art import draw

    names = {
        "feature.lofted_cut",
        "feature.face_seats",
        "feature.sweep",
        "tree.material",
        "feature.extrude",
        "feature.edge_flange",
        "file.close_all",
        "sketch.trim",
        "filter.sketch",
        "view.home",
        "select.plane",
        "file.save",
        "feature.heal_edges",
        "feature.push_pull",
        "feature.split_line",
    }
    drawings = draw(style, names)
    assert drawings.keys() == names
    for name, svg in drawings.items():
        assert svg.encode() == (ROOT / style / f"{name}.svg").read_bytes(), name


@pytest.mark.parametrize("style", ["modern", "classic"])
def test_command_marks(style: str) -> None:
    """The tree, filter and selection icons must be distinguishable."""
    for item in ("plane", "sketch"):
        assert (
            len(
                {
                    (ROOT / style / f"{group}.{item}.svg").read_bytes()
                    for group in ("tree", "filter", "select")
                }
            )
            == 3
        )


def test_quiet_close() -> None:
    """A thin neutral stroke stays quiet in both Modern finishes."""
    from fdcad.ui.icons.art import professional

    root = ElementTree.parse(ROOT / "modern/ui.close_tab.svg")
    paths = root.findall(".//{*}path")
    assert len(paths) == 1
    assert float(paths[0].attrib["stroke-width"]) <= 4
    assert professional(paths[0].attrib["stroke"]) == paths[0].attrib["stroke"]
    ink = bytes.fromhex(paths[0].attrib["stroke"][1:])
    assert max(ink) - min(ink) < 35
