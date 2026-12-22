"""The drawn icon sets (D2908): Professional, Kiddo and Classic themes.

``modern`` and ``classic`` hold one full colour drawing per icon under the same
names as the line icons. Both work on light and dark panels, so a light theme
and its dark partner share a set. The Professional themes show the modern set in
muted colours (D2947). Every other theme keeps the line icons.
"""

from __future__ import annotations

import colorsys
import re
from functools import cache

from fdcad.ui.preferences.settings import Theme

SETS = {
    Theme.PRO_LIGHT: "modern",
    Theme.PRO_DARK: "modern",
    Theme.COLOUR_LIGHT: "modern",
    Theme.COLOUR_DARK: "modern",
    Theme.COLOUR_CLASSIC_LIGHT: "classic",
    Theme.COLOUR_CLASSIC_DARK: "classic",
}
#: Themes that show their set in muted colours.
MUTED = {Theme.PRO_LIGHT, Theme.PRO_DARK}
_HEX = re.compile(r"#[0-9A-Fa-f]{6}")
#: The see through steps of a shadow.
_SHADE = re.compile(r'stop-opacity="(0\.[1-4]\d)"')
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


#: What each hue family of the modern set turns into: up to which hue, then the new hue,
#: the lightness of its darkest shade, how far the shades spread and the strength.
_FAMILIES = (
    (20, 6, 0.06, 0.80, 0.56),  # red: taken away
    (60, 38, 0.06, 0.80, 0.70),  # gold: edges, arrows and values
    (195, 158, 0.07, 0.72, 0.44),  # green: new material
    (236, 213, 0.12, 0.80, 0.15),  # blue: the part itself, now steel
    (258, 214, 0.08, 0.74, 0.55),  # indigo: the second body or face
    (300, 228, 0.10, 0.76, 0.36),  # violet: planes and sketches
    (361, 6, 0.06, 0.80, 0.56),  # red again
)


@cache
def _muted(colour: str) -> str:
    r, g, b = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    hue, light, strength = colorsys.rgb_to_hls(r, g, b)
    if strength < 0.05:
        return colour
    new, low, spread, strong = next(f[1:] for f in _FAMILIES if hue * 360 < f[0])
    mixed = colorsys.hls_to_rgb(new / 360, low + light * spread, strong)
    return "#" + "".join(f"{round(v * 255):02X}" for v in mixed)


def professional(text: str) -> str:
    """The drawing in muted colours with a fainter shadow: the part is steel, and
    colour is left for what the tool does (D2947)."""
    text = _HEX.sub(lambda m: _muted(m[0].upper()), text)
    return _SHADE.sub(lambda m: f'stop-opacity="{float(m[1]) / 2:.2f}"', text)
