"""Draw the two full colour SVG sets from original geometry."""

from pathlib import Path

from . import (
    classic,
    context,
    corner,
    edit,
    evaluate,
    field,
    files,
    gloss,
    graph,
    helper,
    modern,
    printing,
    ribbon,
    selection,
    ui,
    utilities,
    variants,
)
from .commands import Commands
from .direct import Direct
from .features import Features
from .placement import OFFSETS
from .relation import Relation
from .shapes import Icon
from .sketch import Sketch
from .tree import Tree
from .view import View

COMMANDS = {
    "file": files.draw,
    "edit": edit.draw,
    "evaluate": evaluate.draw,
    "select": selection.draw,
    "corner": corner.draw,
    "context": context.draw,
    "field": field.draw,
    "filter": field.draw,
    "graph": graph.draw,
    "helper": helper.draw,
    "ribbon": ribbon.draw,
    "print": printing.draw,
    "tools": utilities.draw,
    "ui": ui.draw,
    "help": ui.draw,
}


ROOT = Path(__file__).resolve().parents[2] / "src/fdcad/ui/icons"


def draw(style: str, names: set[str] | None = None) -> dict[str, str]:
    """Return SVG source for the named icons or the whole set."""
    finish = {"modern": modern, "classic": classic}[style]
    if names is None:
        names = {p.stem for p in ROOT.glob("*.svg")}
    icons: dict[str, Icon] = {}
    Features(finish, icons).render()
    Direct(finish, icons).render()
    for section in (Sketch, Relation, Tree, View):
        section(finish, icons).render()
    commands = Commands(finish, icons)
    for name in sorted(names):
        group, item = name.split(".")
        if group in ("filter", "select") and item in ("sketch", "plane"):
            continue
        if group not in ("feature", "sketch", "tree", "view", "relation"):
            icons[name] = commands.draw(group, item, COMMANDS[group])
    if finish is classic:
        variants.render(icons)
        icons.update(
            {
                "feature.hole": gloss.hole(),
                "feature.shell": gloss.shell(),
                "feature.revolve": gloss.revolve(),
                "sketch.sketch": gloss.sketch(),
            }
        )
    solids = gloss if finish is classic else modern
    icons.update(
        {
            "feature.extrude": solids.extrude(),
            "feature.extruded_cut": solids.cut(),
            "feature.fillet": solids.edge(True),
            "feature.chamfer": solids.edge(False),
            "feature.linear_pattern": solids.pattern(),
            "feature.mirror": solids.mirror(),
            "tree.plane": solids.plane(),
        }
    )
    # Reuse the actual tree geometry, including its original gradient IDs.
    for action in ("select", "filter"):
        for item in ("plane", "sketch"):
            name = f"{action}.{item}"
            if name in names:
                commands.begin(name)
                icon = icons[f"tree.{item}"]
                commands.i.definitions.extend(icon.definitions)
                commands.i.elements.extend(['<g transform="scale(.84)">', *icon.elements, "</g>"])
                path = (
                    "M26 25H46L39 34V42L33 46V34Z"
                    if action == "filter"
                    else "M27 21L46 34L39 35L44 44L39 46L34 37L28 42Z"
                )
                commands.face("amber", path, "24")
    result = {}
    for name in sorted(names):
        svg = icons[name].svg()
        if finish is classic and name in OFFSETS:
            x, y, k = OFFSETS[name]
            svg = svg.replace(
                "</defs>", f'</defs><g transform="translate({x:.2f} {y:.2f}) scale({k:.3f})">'
            ).replace("</svg>", "</g></svg>")
        result[name] = svg
    return result
