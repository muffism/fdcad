"""The submenus of the Insert menu (D2974).

About 115 commands stood in one list, taller than most screens. The everyday features
stay in the menu itself. The others go into submenus named after the group or command
tab where the same buttons are, so there is one set of names to learn.
"""

from __future__ import annotations

from collections.abc import Iterator

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu

from fdcad.ui import strings, strings_import, strings_phase3, strings_sheetmetal
from fdcad.ui.command_tabs.tabs import BODIES_GROUPS, PRINT_GROUPS, Group

DIRECT = (
    "feature.move_face",
    "feature.offset_face",
    "feature.delete_face",
    "feature.merge_faces",
    "feature.face_relation",
)
HOLES = (
    "feature.hole",
    "feature.modeled_thread",
    "feature.cosmetic_thread",
    "feature.ring_groove",
    "feature.oring_groove",
)
PATTERNS = (
    "feature.linear_pattern",
    "feature.circular_pattern",
    "feature.sketch_pattern",
    "feature.table_pattern",
    "feature.point_pattern",
    "feature.fill_pattern",
    "feature.pattern_chain",
    "feature.mirror",
)


def _flat(group: Group) -> Iterator[str]:
    """The command ids of a command tab group, in the order of its buttons."""
    _title, large, columns = group
    for item in [*large, *(i for column in columns for i in column)]:
        yield from [item] if isinstance(item, str) else item


def submenus() -> list[tuple[str, list[str]]]:
    """Title and command ids of each submenu, in menu order."""
    from fdcad.ui.sheet_metal.flow import COMMANDS

    bodies, deform, imports = BODIES_GROUPS
    return [
        (strings.MENU_HOLES, list(HOLES)),
        (strings_phase3.GROUP_PATTERN, list(PATTERNS)),
        (strings_phase3.GROUP_DIRECT, list(DIRECT)),
        (strings.TAB_BODIES, list(_flat(bodies))),
        (strings.GROUP_DEFORM, list(_flat(deform))),
        (strings.TAB_PRINT, list(_flat(PRINT_GROUPS[0]))),
        (strings_sheetmetal.TAB_SHEET_METAL, list(COMMANDS)),
        (strings.GROUP_IMPORT, list(_flat(imports))),
    ]


def arrange(menu: QMenu, actions: dict[str, QAction]) -> None:
    """Move the commands of the filled Insert ``menu`` into their submenus. A command
    with no group stays in the menu, so a new one is never lost."""
    in_menu = {id(action) for action in menu.actions()}
    curves = next(
        (a.menu() for a in menu.actions() if a.text() == strings_import.MENU_CURVES), None
    )
    spiral = actions.get("feature.transition_spiral")
    if isinstance(curves, QMenu) and spiral is not None:
        menu.removeAction(spiral)
        curves.addAction(spiral)
    menu.addSeparator()
    for title, commands in submenus():
        chosen = [actions[c] for c in commands if c in actions and id(actions[c]) in in_menu]
        if not chosen:
            continue
        sub = menu.addMenu(title)
        sub.setToolTipsVisible(menu.toolTipsVisible())
        for action in chosen:
            menu.removeAction(action)
            sub.addAction(action)
    # The separators between the old blocks: one is enough.
    after_separator = True
    for action in menu.actions():
        if action.isSeparator() and after_separator:
            menu.removeAction(action)
        after_separator = action.isSeparator()
