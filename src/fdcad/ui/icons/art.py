"""The drawn icon sets of the Colourful themes (D2908).

``modern`` and ``classic`` hold one full colour drawing per icon under the same
names as the line icons. Both work on light and dark panels, so a light theme
and its dark partner share a set. Every other theme keeps the line icons.
"""

from __future__ import annotations

import re

from fdcad.ui.preferences.settings import Theme

SETS = {
    Theme.COLOUR_LIGHT: "modern",
    Theme.COLOUR_DARK: "modern",
    Theme.COLOUR_CLASSIC_LIGHT: "classic",
    Theme.COLOUR_CLASSIC_DARK: "classic",
}
_HEX = re.compile(r"#[0-9A-Fa-f]{6}")
#: How far the palest part of a one ink drawing goes towards the panel behind it.
_FADE = 0.7


def one_ink(text: str, ink: str, paper: str) -> str:
    """The drawing in shades between ``ink`` and ``paper``: dark parts take the ink.

    Disabled icons and quiet status marks keep their shape and lose their colours.
    """
    first = [int(ink[i : i + 2], 16) for i in (1, 3, 5)]
    last = [int(paper[i : i + 2], 16) for i in (1, 3, 5)]

    def shade(match: re.Match[str]) -> str:
        r, g, b = (int(match[0][i : i + 2], 16) for i in (1, 3, 5))
        part = _FADE * (0.299 * r + 0.587 * g + 0.114 * b) / 255
        mixed = (round(a + (z - a) * part) for a, z in zip(first, last, strict=True))
        return "#" + "".join(f"{v:02X}" for v in mixed)

    return _HEX.sub(shade, text)
