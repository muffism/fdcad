"""Keeps a growing feature preview in the view (D3001).

A depth that is typed or dragged can make the preview larger than the view. When the user
saw all of it before, the view zooms out just far enough, in one short turn. It rests
while the preview gets smaller again and during a drag (the drag reads its distance from
the screen), and leaves the view alone once the user has zoomed in or moved it. When the
panel closes, the view goes back to where it was, unless what was made needs the room.
"""

from __future__ import annotations

import contextlib
import math
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from fdcad.ui.viewport import look
from fdcad.ui.viewport.views import CameraPose, Vec3

if TYPE_CHECKING:
    from fdcad.ui.viewport.widget import ViewportWidget


def same_pose(a: CameraPose, b: CameraPose) -> bool:
    """True when both look at the same thing in the same size (apart from rounding)."""
    near = 1e-4 * max(abs(a.scale), abs(b.scale), 1e-9)
    if abs(a.scale - b.scale) > near:
        return False
    if any(abs(p - q) > near for p, q in zip(a.center, b.center, strict=True)):
        return False
    return all(abs(p - q) < 1e-6 for p, q in zip(a.direction, b.direction, strict=True))


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def pose_around(pose: CameraPose, box: Any, aspect: float) -> CameraPose:
    """``pose`` moved and zoomed out, never in, so that it shows all of ``box`` with the
    margin of Zoom to Fit (parallel projection)."""
    lo, hi = box.CornerMin(), box.CornerMax()
    d, c = pose.direction, pose.center
    right = _cross(d, pose.up)
    size = math.hypot(*right) or 1.0
    right = (right[0] / size, right[1] / size, right[2] / size)
    up = _cross(right, d)  # the camera's own need not be square to where it looks
    corners = [
        (x - c[0], y - c[1], z - c[2])
        for x in (lo.X(), hi.X())
        for y in (lo.Y(), hi.Y())
        for z in (lo.Z(), hi.Z())
    ]
    sizes, moved = [], list(c)
    for axis in (right, up):
        along = [sum(p * a for p, a in zip(q, axis, strict=True)) for q in corners]
        sizes.append((max(along) - min(along)) / (1.0 - look.FIT_MARGIN))
        middle = (max(along) + min(along)) / 2
        moved = [m + middle * a for m, a in zip(moved, axis, strict=True)]
    wide, high = sizes
    aspect = aspect or 1.0
    # The camera's scale is the smaller side of what it shows.
    needed = max(high, wide / aspect) if aspect >= 1 else max(wide, high * aspect)
    return replace(pose, center=(moved[0], moved[1], moved[2]), scale=max(needed, pose.scale))


class PreviewFollow:
    """Zooms ``widget`` out when a preview the user saw whole grows out of the view."""

    def __init__(self, widget: ViewportWidget) -> None:
        self.widget = widget
        #: The camera in which the whole preview was last seen, or None.
        self.whole: CameraPose | None = None
        #: The user's own camera, from before the first zoom out for this panel.
        self.start: CameraPose | None = None
        self._last: Any = None  # the box of the last preview

    def finish(self, accepted: bool) -> None:
        """The panel closed: go back to the user's own view. After OK only when all of
        what was made shows there."""
        w, start, last = self.widget, self.start, self._last
        self.start = self._last = None
        if start is None or w._view is None:
            return
        now = w._pose()
        target = w._turn[1] if w._turn is not None else now
        if self.whole is None or not same_pose(self.whole, target):
            return  # the user moved the view since
        if accepted and last is not None:
            w._set_pose(start)
            fits = not w.box_outside_view(last)
            w._set_pose(now)
            if not fits:
                return
        self.whole = start
        w.glide_to(start, self._arrived)

    def update(self) -> None:
        """A preview is shown, or a drag has ended: zoom out when it does not fit."""
        w = self.widget
        data, view = w._preview_data, w._view
        if view is None or data is None or w._drag_state is not None:
            return
        if not data.follow or data.geometry.shape is None:
            return
        if w._turn is not None and w._turn[4] != self._arrived:
            w._finish_turn()  # a turn to another view: end it first
        running = w._turn
        now = w._pose()
        # While the last zoom out still runs, what counts is where it ends.
        target = running[1] if running is not None else now
        try:
            w._set_pose(target)
            preview = _box([data.geometry.shape])
            if preview.IsVoid():
                return
            self._last = preview
            if not w.box_outside_view(preview):
                self.whole = target
                return
            if self.whole is None and not w.part_outside_view() and w._part is not None:
                self.whole = target  # the first preview: the user looks at the whole part
            if self.whole is None or not same_pose(self.whole, target):
                self.start = None
                return  # the user zoomed in or moved the view: it stays there
            wanted = _box([data.geometry.shape])
            if w._part is not None:
                wanted.Add(_box([w._part.Shape()]))
            camera = view.Camera()
            if camera.IsOrthographic():
                end = pose_around(target, wanted, camera.Aspect())
            else:
                view.FitAll(wanted, look.FIT_MARGIN, False)
                end = w._pose()
        finally:
            w._set_pose(now)
        self.whole = end
        self.start = self.start or target
        w.glide_to(end, self._arrived)

    def _arrived(self) -> None:
        """The camera itself may round what it was given: compare with what it holds."""
        with contextlib.suppress(AssertionError):
            self.whole = self.widget._pose()


def _box(shapes: list[Any]) -> Any:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    for shape in shapes:
        BRepBndLib.Add_s(shape, box)
    return box
