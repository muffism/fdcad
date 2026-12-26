"""Suction cups and floating islands in the print orientation (TR409, DECISIONS D1213,
D3096). All numpy (CLAUDE.md 5A rule 2).

For cups the part, as it lies on the bed, is seen from below on a grid: each cell
holds the height of the lowest surface above it. The surfaces facing down are sampled
densely and the lowest sample wins in each cell.

A suction cup is a hollow that opens toward the bed: turned upside down it would
hold water. Air or resin trapped there cannot get out, so the print sticks, tears
or fails. The grid is filled the way water fills pits (each cell rises to the
lowest rim it can spill over; cells with no part over them drain), and cells that
rise more than a tolerance belong to cups.

A floating island is a local lowest point that is not on the bed: printing it
starts in mid air, so it needs support. These are found on the triangles themselves:
points of one height with nothing lower beside them, material above them, and neither
the bed nor another body of the part right below.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray
from OCP.TopoDS import TopoDS_Shape

#: Cells along the longer side of the part's footprint.
CELLS = 160
#: Height a cup must hold, and the height counted as on the bed, in mm.
CUP_DEPTH = 0.5
BED = 0.05
#: Points this close in height are level, in mm.
LEVEL = 1e-4
#: An island hangs down by a layer at least, in mm: less is a ripple of the triangles.
HANG = 0.2
#: How far below an island another body of the part may be to carry it, in mm.
TOUCH = 0.02
#: Island and point pairs looked at in one go (memory: a byte each).
PAIRS = 20_000_000
#: Rounds of the pit filling at most.
ROUNDS = 2000


@dataclass(frozen=True)
class Found:
    """Cups (count, deepest in mm, the middle of each) and islands (their lowest points)."""

    cups: int
    deepest: float
    cup_points: list[tuple[float, float, float]]
    islands: list[tuple[float, float, float]]


def _triangles(shape: TopoDS_Shape) -> NDArray[np.float32]:
    from fdcad.core.io.export import MeshSettings, triangles

    return triangles(shape, MeshSettings(0.05, 0.5))


def heightmap(
    triangles: NDArray[np.float32], cells: int = CELLS
) -> tuple[NDArray[np.float64], float, tuple[float, float]]:
    """The lowest surface height over each cell (inf where nothing is over it), the cell
    size and the grid's corner, with the part's lowest point at height 0."""
    every = triangles.astype(np.float64)
    lo, hi = every.min(axis=(0, 1)), every.max(axis=(0, 1))
    size = max(hi[0] - lo[0], hi[1] - lo[1]) / cells or 1.0
    nx = int(np.ceil((hi[0] - lo[0]) / size)) + 3
    ny = int(np.ceil((hi[1] - lo[1]) / size)) + 3
    corner = (float(lo[0] - size), float(lo[1] - size))
    grid = np.full((nx, ny), np.inf)
    normal = np.cross(every[:, 1] - every[:, 0], every[:, 2] - every[:, 0])
    down = normal[:, 2] < -1e-12
    tris = every[down]
    if len(tris):
        # Three samples per cell along the longest side seen from below, and as many
        # rows across as the triangle is wide: the side of a round is made of triangles
        # as long as the part and narrower than a cell.
        sides = np.roll(tris, -1, axis=1) - tris
        length = np.hypot(sides[:, :, 0], sides[:, :, 1])
        first = np.argmax(length, axis=1)
        row = np.arange(len(tris))
        base = length[row, first]
        p0, p1 = tris[row, first], tris[row, (first + 1) % 3]
        p2 = tris[row, (first + 2) % 3]
        along = np.maximum(np.ceil(base / size * 3), 1).astype(np.int64)
        width = -normal[down, 2] / np.maximum(base, 1e-12)
        across = np.maximum(np.ceil(width / size * 3), 1).astype(np.int64)
        count = (along + 1) * (across + 1)
        owner = np.repeat(row, count)
        local = np.arange(owner.size) - np.repeat(np.cumsum(count) - count, count)
        a = (local % (along[owner] + 1) / along[owner])[:, None]
        b = (local // (along[owner] + 1) / across[owner])[:, None]
        p = (1 - b) * ((1 - a) * p0[owner] + a * p1[owner]) + b * p2[owner]
        cx = np.clip(((p[:, 0] - corner[0]) / size).astype(np.int64), 0, nx - 1)
        cy = np.clip(((p[:, 1] - corner[1]) / size).astype(np.int64), 0, ny - 1)
        np.minimum.at(grid, (cx, cy), p[:, 2])
    return grid - lo[2], size, corner


def _neighbours(a: NDArray[np.float64], fill: float) -> list[NDArray[np.float64]]:
    return _shifts(a, fill)


def _labels(mask: NDArray[np.bool_]) -> tuple[NDArray[np.int64], int]:
    """Connected groups of ``mask`` cells (4 neighbours): a label per cell, -1 outside."""
    big = np.iinfo(np.int64).max
    index = np.arange(mask.size, dtype=np.int64).reshape(mask.shape)
    lab = np.where(mask, index, big)
    for _round in range(ROUNDS):
        low = np.where(mask, np.minimum.reduce([lab, *_shifts(lab, big)]), big)
        if np.array_equal(low, lab):
            break
        lab = low
    ids = np.unique(lab[mask])
    out = np.full(mask.shape, -1, dtype=np.int64)
    out[mask] = np.searchsorted(ids, lab[mask])
    return out, len(ids)


def _shift(a: NDArray[Any], dx: int, dy: int, fill: Any) -> NDArray[Any]:
    """``a`` moved so each cell holds its neighbour at (+dx, +dy)."""
    out = np.full_like(a, fill)
    xs = slice(max(dx, 0), a.shape[0] + min(dx, 0))
    ys = slice(max(dy, 0), a.shape[1] + min(dy, 0))
    xd = slice(max(-dx, 0), a.shape[0] + min(-dx, 0))
    yd = slice(max(-dy, 0), a.shape[1] + min(-dy, 0))
    out[xd, yd] = a[xs, ys]
    return out


def _shifts(a: NDArray[Any], fill: Any) -> list[NDArray[Any]]:
    return [_shift(a, dx, dy, fill) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]


def _level_groups(z: NDArray[np.float64], edges: NDArray[np.int64]) -> NDArray[np.int64]:
    """For each point the lowest index among the points joined to it at its height."""
    level = edges[np.abs(z[edges[:, 0]] - z[edges[:, 1]]) <= LEVEL]
    group = np.arange(len(z))
    while True:
        low = group.copy()
        np.minimum.at(low, level[:, 0], group[level[:, 1]])
        np.minimum.at(low, level[:, 1], group[level[:, 0]])
        low = low[low]  # follow the label's own label: long chains join in a few rounds
        if np.array_equal(low, group):
            return group
        group = low


def _ripples(
    lowest: NDArray[np.int64],
    group: NDArray[np.int64],
    z: NDArray[np.float64],
    edges: NDArray[np.int64],
) -> NDArray[np.bool_]:
    """Which of the groups in ``lowest`` reach a lower point without rising by ``HANG``."""
    count = len(z)
    ends = np.concatenate([edges, edges[:, ::-1]])
    ends = ends[np.argsort(ends[:, 0], kind="stable")]
    start, to = np.searchsorted(ends[:, 0], np.arange(count + 1)), ends[:, 1]
    out = np.zeros(len(lowest), dtype=bool)
    step = max(1, PAIRS // count)
    for first in range(0, len(lowest), step):  # a few groups of islands, not points
        part = lowest[first : first + step]
        number = np.full(count, -1)
        number[part] = np.arange(len(part))
        point = np.nonzero(number[group] >= 0)[0]
        owner = number[group[point]]
        seen = np.zeros((len(part), count), dtype=bool)
        seen[owner, point] = True
        reached = np.zeros(len(part), dtype=bool)
        while len(point):
            many = start[point + 1] - start[point]
            owner = np.repeat(owner, many)
            offset = np.repeat(start[point] - (np.cumsum(many) - many), many)
            near = to[offset + np.arange(len(offset))]
            going = (z[near] < z[part[owner]] + HANG) & ~seen[owner, near]
            owner, near = owner[going], near[going]
            reached[owner[z[near] < z[part[owner]] - LEVEL]] = True
            going = ~reached[owner]
            pair = np.unique(owner[going] * count + near[going])
            owner, point = pair // count, pair % count
            seen[owner, point] = True
        out[first : first + step] = reached
    return out


def floating_islands(
    shape: TopoDS_Shape, mesh: NDArray[np.float32] | None = None
) -> list[tuple[float, float, float]]:
    """A point of every place of ``shape`` that starts in mid air, as it lies on the bed."""
    from fdcad.core.io.export import indexed_mesh
    from fdcad.core.occ import point_inside

    mesh = _triangles(shape) if mesh is None else mesh
    if len(mesh) == 0:
        return []
    points, tris = indexed_mesh(mesh)
    z = points[:, 2] - points[:, 2].min()
    pairs = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    edges = np.unique(np.sort(pairs, axis=1), axis=0)
    group = _level_groups(z, edges)
    lower = np.zeros(len(z), dtype=bool)
    for a, b in ((0, 1), (1, 0)):
        falls = z[edges[:, b]] < z[edges[:, a]] - LEVEL
        lower[group[edges[falls, a]]] = True
    corners = points[tris]
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 2]
    # Negative: the faces round the group look down, so the material is above it.
    side = np.bincount(group[tris].ravel(), np.repeat(facing, 3), len(z))
    own = group == np.arange(len(z))
    lowest = np.nonzero(own & ~lower & (side < 0) & (z > BED))[0]
    lowest = lowest[~_ripples(lowest, group, z, edges)]
    flat = (group[tris] == group[tris[:, :1]]).all(axis=1) & (facing < 0)
    out = []
    for g in lowest:  # islands: a few, one point each
        members = points[group == g]
        faces = corners[flat & (group[tris[:, 0]] == g)].mean(axis=1)
        spots = faces if len(faces) else members
        far = np.linalg.norm(spots - members.mean(axis=0), axis=1)
        x, y, height = (float(v) for v in spots[np.argmin(far)])
        if not point_inside(shape, (x, y, height - TOUCH), 1e-7):
            out.append((x, y, height))
    return out


def find(shape: TopoDS_Shape, cells: int = CELLS) -> Found:
    """Cups and islands of ``shape`` as it lies on the bed (Z up)."""
    mesh = _triangles(shape)
    if len(mesh) == 0:
        return Found(0, 0.0, [], [])
    grid, size, corner = heightmap(mesh, cells)
    over = np.isfinite(grid)
    # Upside down the bottom surface is a landscape of height -grid; water fills its
    # pits up to the lowest rim. Cells with nothing over them, and the border, drain.
    land = np.where(over, -grid, -np.inf)
    level = np.where(over, np.inf, -np.inf)
    level[0, :] = level[-1, :] = level[:, 0] = level[:, -1] = -np.inf
    for _round in range(ROUNDS):
        lowest = np.minimum.reduce(_neighbours(level, -np.inf))
        new = np.maximum(land, np.minimum(level, lowest))
        if np.array_equal(new, level):
            break
        level = new
    depth = np.where(over & np.isfinite(level), level - np.where(over, land, 0.0), 0.0)
    cup_cells = depth > CUP_DEPTH
    labels, cups = _labels(cup_cells)
    cup_points = []
    for k in range(cups):  # a few cups: one point each
        xs, ys = np.nonzero(labels == k)
        m = np.argmax(depth[xs, ys])
        x, y = xs[m], ys[m]
        cup_points.append(
            (corner[0] + (x + 0.5) * size, corner[1] + (y + 0.5) * size, float(grid[x, y]))
        )
    islands = floating_islands(shape, mesh)
    return Found(cups, float(depth.max()) if cups else 0.0, cup_points, islands)
