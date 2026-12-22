"""Turn style: free, turntable or arcball (TR415 item 1, D1001)."""

from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint, QPointF, QSettings, Qt
from pytestqt.qtbot import QtBot

from fdcad.ui.preferences.settings import Settings
from fdcad.ui.viewport.arcball import arcball_turn, on_ball
from fdcad.ui.viewport.views import STANDARD_VIEWS, Vec3, level_tilt
from fdcad.ui.viewport.widget import ViewportWidget
from tests.ui.test_view_centre import _view


def test_ball_points_and_turns() -> None:
    assert on_ball(400, 300, 800, 600) == pytest.approx((0.0, 0.0, 1.0))
    assert on_ball(800, 300, 800, 600)[2] == 0.0  # off the ball: on its rim
    axis, angle = arcball_turn((400, 300), (400, 300), 800, 600)
    assert angle == 0.0
    axis, angle = arcball_turn((400, 300), (500, 300), 800, 600)
    assert axis == pytest.approx((0.0, 1.0, 0.0))  # a drag right turns about up
    assert angle == pytest.approx(math.asin(100 / 300))
    axis, _angle = arcball_turn((790, 300), (400, 600), 800, 600)
    assert abs(axis[2]) > 0.99  # round the rim: about the line of sight


def test_old_upright_setting_becomes_turntable(tmp_path: Path) -> None:
    store = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    store.setValue("view/lock_up", "true")
    settings = Settings(store)
    assert settings.turn_style == "turntable" and settings.lock_up
    settings.turn_style = "arcball"
    assert settings.turn_style == "arcball" and not settings.lock_up


def test_arcball_drag_turns_about_the_centre(qtbot: QtBot) -> None:
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

    view = _view(qtbot)
    view.turn_ms = 0
    view.show_part(BRepPrimAPI_MakeBox(40.0, 40.0, 40.0).Shape())
    view.set_view("iso")
    view.fit_all()
    view.arcball = True
    cam = view._view.Camera()
    centre, before = cam.Center(), cam.Eye()
    middle = QPoint(view.width() // 2, view.height() // 2)
    qtbot.mousePress(view, Qt.MouseButton.MiddleButton, pos=middle)
    qtbot.mouseMove(view, middle + QPoint(80, 30))
    qtbot.mouseRelease(view, Qt.MouseButton.MiddleButton, pos=middle + QPoint(80, 30))
    after = view._view.Camera().Eye()
    assert after.Distance(before) > 1e-3  # it turned
    assert after.Distance(centre) == pytest.approx(before.Distance(centre), rel=1e-6)


def _turntable(view: str, x: float, y: float, axis: Vec3 = (0.0, 1.0, 0.0)) -> tuple[Vec3, Vec3]:
    """Eye direction and up after one middle drag from a standard view, with no window."""
    from OCP.gp import gp_Dir, gp_Pnt
    from OCP.Graphic3d import Graphic3d_Camera

    eye, up = STANDARD_VIEWS[view]
    cam = Graphic3d_Camera()
    cam.SetEyeAndCenter(gp_Pnt(*(100 * c for c in eye)), gp_Pnt(0, 0, 0))
    cam.SetUp(gp_Dir(*up))
    cam.OrthogonalizeUp()
    fake = SimpleNamespace(
        _orbit_start=(cam.Eye(), cam.Center(), cam.Up()),
        turn_centre=None,
        lock_up=True,
        up_axis=lambda: axis,
        ORBIT_RATE=ViewportWidget.ORBIT_RATE,
        _view=SimpleNamespace(Camera=lambda: cam, Redraw=lambda: None),
    )
    ViewportWidget._orbit(fake, QPointF(x, y))  # type: ignore[arg-type]
    e, u = cam.Eye(), cam.Up()
    n = math.sqrt(e.X() ** 2 + e.Y() ** 2 + e.Z() ** 2)
    return (e.X() / n, e.Y() / n, e.Z() / n), (u.X(), u.Y(), u.Z())


def test_turntable_sideways_drag_keeps_the_part_level() -> None:
    """D2930: it turned about Z, so 400 px sideways left the part upside down."""
    eye, up = _turntable("iso", 400, 0)
    assert up[1] == pytest.approx(math.sqrt(2 / 3))  # as upright as before
    assert eye == pytest.approx((-1 / math.sqrt(3), 1 / math.sqrt(3), -1 / math.sqrt(3)))


def test_turntable_stops_at_straight_above_and_below() -> None:
    eye, _up = _turntable("iso", 0, 500)
    assert eye == pytest.approx((0, 1, 0), abs=1e-6)
    eye, _up = _turntable("iso", 130, -500)
    assert eye == pytest.approx((0, -1, 0), abs=1e-6)
    eye, up = _turntable("top", 0, -200)  # a quarter turn down from above
    assert eye == pytest.approx((0, 0, 1), abs=1e-6) and up[1] == pytest.approx(1.0)


def test_turntable_follows_the_parts_own_up() -> None:
    _eye, up = _turntable("bottom", 200, 0, axis=(0.0, 0.0, 1.0))
    assert up == pytest.approx((0, 0, 1), abs=1e-6)
    # A view that is tilted already has no stop.
    assert level_tilt((0, 0, 1), (0.6, 0.8, 0), (0, 1, 0), 3.0) == 3.0


def test_part_up_follows_its_view_frame() -> None:
    from fdcad.ui.main_window.view_frame import part_up

    assert part_up({}) == pytest.approx((0, 1, 0))
