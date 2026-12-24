"""Whether a thread suits the hole or shaft it is on, and the size that does (D3000).
No Qt.

A thread needs a hole of about its tap drill or a shaft of its major diameter. On a
hole that already has the major diameter a cut thread is only a scratch: the part looks
threaded, but no screw holds in it.
"""

from __future__ import annotations

from fdcad.core.features import hole_data

#: How close a hole or shaft must be to a size's drill or diameter to pick it, mm (D589).
SIZE_MATCH = 0.15
#: The same for a size of the other system, metric or inch: only a real match counts.
OTHER_MATCH = 0.03
#: A hole that matches nothing gets the part's own size with a tap drill this near, mm.
LOOSE_MATCH = 0.3
#: A thread lower than this share of its full height does not hold.
LEAST_HEIGHT = 0.25
#: Height of the basic 60 degree thread per pitch (ISO 68: 5/8 of the triangle).
ISO_HEIGHT = 0.541266
#: The other forms that ``modeled_thread`` cuts, as heights per pitch.
_HEIGHTS = {"iso": ISO_HEIGHT, "printable": 0.3125, "round": 0.25}


def _nearest(standard: str, diameter: float, drill: bool, match: float) -> str | None:
    rows = [
        (abs((s.tap_drill if drill else s.diameter) - diameter), i, s.name)
        for i, s in enumerate(hole_data.sizes(standard))
    ]
    off, _i, name = min(rows)
    return name if off <= match + 1e-9 else None


def fitting_size(diameter: float, internal: bool, inch: bool = False) -> str | None:
    """The standard size for a hole or shaft ``diameter`` mm wide, or None.

    A shaft has the size's major diameter. A hole has its tap drill; one that is no tap
    drill gets the size it is as wide as, since that is what it was most likely drawn
    for (``fit_note`` then says how wide it must be). The part's own sizes, metric or
    inch, come before the others: a 5.5 mm hole in a metric part gets no inch thread
    because an inch drill is 0.06 mm away (D2995).
    """
    own, other = ("ansi", "iso") if inch else ("iso", "ansi")
    for drill in (True, False) if internal else (False,):
        name = _nearest(own, diameter, drill, SIZE_MATCH)
        if name is not None:
            return name
    name = _nearest(other, diameter, internal, OTHER_MATCH)
    if name is not None:
        return name
    return _nearest(own, diameter, True, LOOSE_MATCH) if internal else None


def tap_drill(major: float, pitch: float) -> float:
    """The hole to drill for a thread: from the table, else major minus pitch."""
    for standard in hole_data.STANDARDS:
        for size in hole_data.sizes(standard):
            if abs(size.diameter - major) < 1e-3 and abs(size.pitch - pitch) < 1e-3:
                return size.tap_drill
    return major - pitch


def thread_height(form: str, pitch: float) -> float | None:
    """The full height of a thread form, or None when it is not known (a sketch)."""
    if form in _HEIGHTS:
        return _HEIGHTS[form] * pitch
    from fdcad.core.features.modeled_thread import FLAT_FORMS

    return FLAT_FORMS[form][2] * pitch if form in FLAT_FORMS else None


def fit_note(
    face: float,
    major: float,
    pitch: float,
    internal: bool,
    method: str = "cut",
    form: str = "iso",
    size: str = "",
    cosmetic: bool = False,
) -> str:
    """What is wrong with a thread on a hole or shaft ``face`` mm wide, or "" when it
    holds. ``method`` is ``cut`` or ``extrude``, as for a modelled thread."""
    height = thread_height(form, pitch)
    if height is None or height <= 0:
        return ""
    minor = major - 2.0 * height
    cut = method == "cut"
    # How much of the thread stands between its root and its crest.
    made = (major - face if cut == internal else face - minor) / 2.0
    if made >= LEAST_HEIGHT * height:
        return ""
    known = next((r for k in ("user", "iso", "ansi") if (r := hole_data.find(k, size))), None)
    named = known is not None and abs(known.diameter - major) < 1e-3  # else it was retyped
    thread = f"{size} thread" if named else f"{major:.4g} mm thread"
    if internal:
        problem = f"the hole is {face:.4g} mm wide, too {'wide' if cut else 'narrow'} for the"
        right = tap_drill(major, pitch) if cut else major
    else:
        problem = f"the shaft is {face:.4g} mm across, too {'thin' if cut else 'thick'} for the"
        right = major if cut else minor
    fix = f"Make the {'hole' if internal else 'shaft'} {right:.4g} mm"
    other = "larger" if internal == cut else "smaller"
    if cosmetic:
        return f"{problem} {thread}. {fix}, or choose a {other} size."
    done = "cut" if cut else "added"
    way = "Extrude Thread" if cut else "Cut Thread"
    return (
        f"{problem} {thread}, so almost nothing is {done}. {fix}, choose a {other} size, "
        f"or choose {way}."
    )
