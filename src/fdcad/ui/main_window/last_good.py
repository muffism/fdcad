"""Keeps the part in sight when nothing of it builds any more (DECISIONS D2975).

When a later feature fails, the part is shown as built before it. When the first solid
fails there is nothing before it, and the view was empty: the part seemed gone. The shape
from the last rebuild that made a body then stays as a faint shape that cannot be picked,
and a bar above the view gives the reason. Both go with the next rebuild that makes a body.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fdcad.ui import strings

if TYPE_CHECKING:
    from fdcad.core.rebuild.engine import RebuildReport
    from fdcad.ui.main_window.window import DocumentTab

KEY = "last_good"
LAYER = "last_good"


def first_error(report: RebuildReport, tab: DocumentTab) -> str:
    """What the first failed feature says, in tree order, or "" when none failed."""
    from fdcad.core.features.base import FeatureState

    for feature in tab.session.document.features:
        result = report.results.get(feature.id)
        if result is not None and result.state is FeatureState.ERROR:
            said = next((i.message for i in result.issues if i.state is FeatureState.ERROR), "")
            return said or strings.CHANGE_ERROR.format(name=feature.name)
    return ""


def show(tab: DocumentTab, report: RebuildReport) -> None:
    """After a rebuild: remember the part, or show the one remembered."""
    from fdcad.ui.print_tools.overlay import show_layer
    from fdcad.ui.themes.theme import DATA

    if report.cancelled:
        return
    if report.body is not None:
        tab.last_good = tab.shown_part() or report.body.shape
        _clear(tab)
        return
    reason = first_error(report, tab)
    shape: Any = tab.last_good
    if not reason or shape is None:  # an empty part, such as after Undo of its first solid
        tab.last_good = None
        _clear(tab)
        return
    tab.last_good_shown = True
    show_layer(tab.viewport, LAYER, [shape], DATA["before_after"], shaded=True)
    tab.message_bars.show_message(KEY, strings.LAST_GOOD_BAR.format(reason=reason), "warning")


def _clear(tab: DocumentTab) -> None:
    from fdcad.ui.print_tools.overlay import show_layer
    from fdcad.ui.themes.theme import DATA

    if tab.last_good_shown:
        tab.last_good_shown = False
        show_layer(tab.viewport, LAYER, [], DATA["before_after"])
        tab.message_bars.close_message(KEY)
