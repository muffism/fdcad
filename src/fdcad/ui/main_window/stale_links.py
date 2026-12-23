"""Says above the view that a sketch no longer follows the part (DECISIONS D2945).

A sketch keeps copies of the part edges it was placed from, and the copies move only
when the user asks (D250). Until then the part is built with the sketch where it was,
which looks like a finished part. The errors panel has the warning and the fix; this bar
shows both where the user looks, and goes when no sketch is out of date.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fdcad.ui import strings

if TYPE_CHECKING:
    from fdcad.ui.main_window.window import DocumentTab, MainWindow

KEY = "stale_links"


def stale(tab: DocumentTab) -> list[tuple[str, str, Any]]:
    """The sketches with copies out of date: id, name and the fix, in tree order."""
    report = tab.session.report
    out: list[tuple[str, str, Any]] = []
    for feature in tab.session.document.features if report is not None else []:
        result = report.results.get(feature.id) if report is not None else None
        for issue in result.issues if result is not None else []:
            out += [
                (feature.id, feature.name, f) for f in issue.fixes if f.action == "update_links"
            ]
    return out


def show(window: MainWindow, tab: DocumentTab) -> None:
    """After a rebuild: show, change or take away the bar."""
    found = stale(tab)
    if not found:
        tab.message_bars.close_message(KEY)
        return
    names = [name for _fid, name, _fix in found]
    text = strings.STALE_LINKS_ONE if len(names) == 1 else strings.STALE_LINKS_MANY
    listed = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
    tab.message_bars.show_message(
        KEY,
        text.format(name=listed),
        "warning",
        (strings.STALE_LINKS_UPDATE, lambda: update(window, tab)),
    )


def update(window: MainWindow, tab: DocumentTab) -> None:
    """Update Copies in every sketch the bar names, as one undo step."""
    found = stale(tab)
    if tab is not window.current or not found:
        return
    undo = tab.session.undo
    undo.beginMacro(strings.STALE_LINKS_UPDATE)
    for fid, _name, fix in found:
        window.apply_fix(fid, fix)
    undo.endMacro()
