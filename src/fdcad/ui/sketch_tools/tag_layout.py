"""Places for the relation tags of a sketch (DECISIONS D3021).

A tag stands beside its item. On a small shape the usual place, right of and below the
item's middle, lay on the shape's own lines, so four tags hid a 6 mm rectangle and a
click on it picked a tag. Here the view is divided into small cells. The cells under a
curve, a point, a dimension text or another tag are taken, and a tag goes to the first
free place round its item. A tag with no free place is left out until there is room.

The cells start at the sketch origin, so a tag does not move when the view is panned.
All curves go in as arrays: no Python loop over points (CLAUDE.md 5A).
"""

from __future__ import annotations

from typing import Any

import numpy as np

#: Side of a cell in pixels.
CELL = 4.0
#: Room round the view, in pixels: a tag that starts outside still sees the curves there.
_MARGIN = 80.0
#: Distance of a tag from its item's middle, across and down, in pixels.
_SIDE, _GAP = 6.0, 4.0
#: Straight pieces of a round curve on screen, and the radius (pixels) from which more
#: are needed to stay on the curve.
_PIECES, _MANY_PIECES, _LARGE = 48, 256, 1500.0

Array = np.ndarray[Any, np.dtype[np.float64]]


class TagSpots:
    """The taken cells of one view of ``width`` by ``height`` pixels. ``origin`` is where
    the sketch origin is on the screen."""

    def __init__(self, width: float, height: float, origin: tuple[float, float]) -> None:
        # Points often lie right between two cells: the same one is taken after a pan.
        self._ox, self._oy = origin[0] - 1e-3, origin[1] - 1e-3
        self._i0 = int(np.floor((-_MARGIN - self._ox) / CELL))
        self._j0 = int(np.floor((-_MARGIN - self._oy) / CELL))
        self._low = np.array([-_MARGIN, -_MARGIN])
        self._high = np.array([width + _MARGIN, height + _MARGIN])
        columns, rows = np.ceil((self._high - self._low) / CELL).astype(int) + 2
        self._taken = np.zeros((int(rows), int(columns)), dtype=bool)

    def add_points(self, points: Array, reach: float = 3.0) -> None:
        """Take the cells of point marks, ``reach`` pixels to each side."""
        for dx, dy in ((0.0, 0.0), (reach, 0.0), (-reach, 0.0), (0.0, reach), (0.0, -reach)):
            self._take(points + np.array([dx, dy]))

    def add_segments(self, a: Array, b: Array) -> None:
        """Take the cells under straight pieces from ``a`` to ``b`` (n by 2, pixels)."""
        if not len(a):
            return
        d = b - a
        with np.errstate(divide="ignore", invalid="ignore"):
            one, two = (self._low - a) / d, (self._high - a) / d
        flat = d == 0.0  # along an axis: inside the view all the way, or nowhere
        inside = (a >= self._low) & (a <= self._high)
        near = np.where(flat, np.where(inside, 0.0, 2.0), np.minimum(one, two))
        far = np.where(flat, np.where(inside, 1.0, -1.0), np.maximum(one, two))
        t0 = np.maximum(near.max(axis=1), 0.0)
        t1 = np.minimum(far.min(axis=1), 1.0)
        seen = t0 <= t1
        a, d, t0, t1 = a[seen], d[seen], t0[seen], t1[seen]
        if not len(a):
            return
        length = np.hypot(d[:, 0], d[:, 1]) * (t1 - t0)
        count = np.ceil(length / (CELL / 2)).astype(int) + 2
        which = np.repeat(np.arange(len(a)), count)
        step = np.arange(len(which)) - np.repeat(np.cumsum(count) - count, count)
        t = t0[which] + (t1 - t0)[which] * step / (count[which] - 1)
        self._take(a[which] + d[which] * t[:, None])

    def add_arcs(self, centres: Array, radii: Array, start: Array, end: Array) -> None:
        """Take the cells under arcs given in pixels, from angle ``start`` to ``end``
        measured on the screen (y down)."""
        large = radii > _LARGE
        for some, pieces in ((~large, _PIECES), (large, _MANY_PIECES)):
            if not some.any():
                continue
            c, r = centres[some], radii[some]
            t = np.linspace(0.0, 1.0, pieces + 1)
            angle = start[some][:, None] + (end - start)[some][:, None] * t
            x = c[:, 0:1] + r[:, None] * np.cos(angle)
            y = c[:, 1:2] + r[:, None] * np.sin(angle)
            pts = np.stack([x, y], axis=2)
            self.add_segments(pts[:, :-1].reshape(-1, 2), pts[:, 1:].reshape(-1, 2))

    def add_box(self, x: float, y: float, w: float, h: float) -> None:
        """Take the cells of a box, such as a dimension text."""
        rows, columns = self._cells(x, y, w, h)
        self._taken[rows, columns] = True

    def place(
        self, x: float, y: float, w: float, h: float, before: int
    ) -> tuple[float, float] | None:
        """The top left corner for a tag of ``w`` by ``h`` on an item whose middle is at
        ``x``, ``y``, or None without room. ``before`` tags of the same middle are placed
        already, so this one may stand that far along. The place is taken."""
        for k in range(before + 1):
            along = k * (w + 2.0)
            right, left = x + _SIDE + along, x - _SIDE - w - along
            below, above = y + _GAP, y - _GAP - h
            for at in ((right, below), (left, below), (right, above), (left, above)):
                rows, columns = self._cells(*at, w, h)
                if not self._taken[rows, columns].any():
                    self._taken[rows, columns] = True
                    return at
        return None

    def _cells(self, x: float, y: float, w: float, h: float) -> tuple[slice, slice]:
        i, j = self._cell(x, y)
        i1, j1 = self._cell(x + w, y + h)
        return slice(max(j, 0), max(j1 + 1, 0)), slice(max(i, 0), max(i1 + 1, 0))

    def _cell(self, x: float, y: float) -> tuple[int, int]:
        return (
            int((x - self._ox) // CELL) - self._i0,
            int((y - self._oy) // CELL) - self._j0,
        )

    def _take(self, points: Array) -> None:
        i = np.floor((points[:, 0] - self._ox) / CELL).astype(int) - self._i0
        j = np.floor((points[:, 1] - self._oy) / CELL).astype(int) - self._j0
        rows, columns = self._taken.shape
        ok = (i >= 0) & (j >= 0) & (i < columns) & (j < rows)
        self._taken[j[ok], i[ok]] = True
