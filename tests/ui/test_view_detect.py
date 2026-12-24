"""What lies under the cursor in the 3D view is the face, edge or vertex there, not
the whole part (IDEAS 83 F2, D2781).

The kernel's ``DetectedCurrentShape`` gives the whole shape of the shown item, and
for the part that is the part itself. Select Other, the view's right click menu,
Paste on a face, Select Through Faces, picking through see through bodies and the
handle snap read what lies under the cursor. These tests run on the offscreen
platform: the view gets a kernel view with no window, and the cursor is a ray, so
the kernel's own picking runs without a graphics card.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from OCP.AIS import AIS_ColoredShape, AIS_Shape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt
from OCP.Graphic3d import Graphic3d_Camera
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX
from OCP.TopoDS import TopoDS_Shape
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from fdcad.ui.main_window.window import DocumentTab, MainWindow
from tests.ui.test_feature_paste import _open_bracket
from tests.ui.test_main_window import _folders, window
from tests.ui.test_workflow import face_with_normal

__all__ = ["_folders", "window"]

PARTS = (TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX)


class _Aimed:
    """The view's interactive context, with ``MoveTo`` at a pixel turned into a ray.

    Picking at a pixel needs a window; picking along a ray does not.
    """

    def __init__(self, context: Any) -> None:
        self.context = context
        self.ray = gp_Ax1(gp_Pnt(0, 0, 100), gp_Dir(0, 0, -1))

    def MoveTo(self, *_args: Any) -> Any:  # noqa: N802 (the kernel's name)
        return self.context.MoveTo(self.ray, _args[2], False)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.context, name)


@pytest.fixture
def view(qapp: QApplication) -> Iterator[Any]:
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        pytest.skip("the 3D viewer needs a display on Linux")
    from fdcad.ui.viewport.widget import ViewportWidget

    v = ViewportWidget()
    v._view = v._viewer.CreateView()  # no window: picking only
    v._context = _Aimed(v._context)
    yield v
    v.release()  # free the kernel view while the widget exists (D2780)
    v.deleteLater()


def _show(view: Any, shape: TopoDS_Shape) -> None:
    """Show ``shape`` as the part with faces, edges and vertices pickable."""
    part = AIS_ColoredShape(shape)
    view._context.Display(part, False)  # as show_part does
    view._part = part
    view._activate()


def _aim(view: Any, at: tuple[float, float, float], toward: tuple[float, float, float]) -> None:
    """Point the cursor's ray at ``at``, coming from 100 mm back along ``toward``."""
    start = gp_Pnt(*(a - 100.0 * t for a, t in zip(at, toward, strict=True)))
    view._context.ray = gp_Ax1(start, gp_Dir(*toward))


def _box() -> TopoDS_Shape:
    return BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()


def _top_face(box: TopoDS_Shape) -> TopoDS_Shape:
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    explorer = TopExp_Explorer(box, TopAbs_FACE)
    while explorer.More():
        face = explorer.Current()
        if BRepAdaptor_Surface(TopoDS.Face(face)).Value(0.0, 0.0).Z() > 9.9:
            plane = BRepAdaptor_Surface(TopoDS.Face(face)).Plane()
            if abs(plane.Axis().Direction().Z()) > 0.99:
                return face
        explorer.Next()
    raise AssertionError("the box has no top face")


# detected_at --------------------------------------------------------------------------


def test_detected_at_gives_the_face_under_the_cursor(view: Any) -> None:
    box = _box()
    _show(view, box)
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))  # the middle of the top face
    found = view.detected_at(QPointF(10, 10))
    assert found, "nothing under the cursor"
    assert all(s.ShapeType() in PARTS for s in found), [s.ShapeType() for s in found]
    assert found[0].IsSame(_top_face(box))
    assert not any(s.IsSame(box) for s in found)


def test_detected_at_gives_the_edge_under_the_cursor(view: Any) -> None:
    _show(view, _box())
    _aim(view, (5.0, 0.0, 10.0), (0.0, 0.0, -1.0))  # on the top face's front edge
    kinds = [s.ShapeType() for s in view.detected_at(QPointF(10, 10))]
    assert TopAbs_EDGE in kinds and TopAbs_FACE in kinds


def test_detected_at_leaves_out_a_face_hidden_for_now(view: Any) -> None:
    box = _box()
    _show(view, box)
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))
    top = _top_face(box)
    view._hidden_faces = [top]
    assert not any(s.IsSame(top) for s in view.detected_at(QPointF(10, 10)))


def test_detected_at_leaves_out_items_that_are_not_the_part(view: Any) -> None:
    _show(view, _box())
    other = AIS_Shape(BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 20), 10.0, 10.0, 10.0).Shape())
    view._context.Display(other, 1, 0, False)  # above the part, nearer the cursor
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))
    found = view.detected_at(QPointF(10, 10))
    assert found and all(s.ShapeType() in PARTS for s in found)
    from OCP.TopExp import TopExp

    from fdcad.core.occ import ShapeMap

    mine = ShapeMap()
    TopExp.MapShapes_s(view._part.Shape(), mine)
    assert all(mine.Contains(s) for s in found)


# The other readers of what lies under the cursor --------------------------------------


def test_snap_finds_the_vertex_under_the_cursor(view: Any) -> None:
    """A drag handle snaps to a vertex of the part (T5.2.4); it never found one."""
    from fdcad.core.features.base import PreviewHandle

    _show(view, _box())
    _aim(view, (10.0, 10.0, 10.0), (-0.577, -0.577, -0.577))  # the corner nearest the eye
    handle = PreviewHandle("depth", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 10.0, snaps=True)
    found = view._snap_target(handle, QPointF(10, 10))
    assert found is not None and found[1] == "vertex"
    assert found[0] == pytest.approx((10.0, 10.0, 10.0))


def test_select_through_faces_finds_the_edge_behind(view: Any) -> None:
    """Select Through Faces (TR64) takes the first edge under the cursor."""
    _show(view, _box())
    view.pick_through = True
    _aim(view, (5.0, 0.0, 10.0), (0.0, 0.0, -1.0))
    view._context.MoveTo(0, 0, view._view, False)
    edge = view._edge_through()
    assert edge is not None and edge.ShapeType() == TopAbs_EDGE


def test_pick_through_a_see_through_body_takes_the_face_behind(view: Any) -> None:
    """A click on a see through body picks what is behind it (TR224 item 1)."""
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    near = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 20), 10.0, 10.0, 10.0).Shape()
    far = _box()
    both = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(both)
    builder.Add(both, near)
    builder.Add(both, far)
    view._see_through = [near]
    _show(view, both)
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))
    view._context.MoveTo(0, 0, view._view, False)
    picked = view._through_pick(Qt.KeyboardModifier.NoModifier)
    assert picked is not None and picked.IsSame(_top_face(far))


# A pane of Split View picks as the main view does (D3042) ------------------------------


@pytest.fixture
def pane(view: Any) -> Iterator[Any]:
    from PySide6.QtWidgets import QWidget

    from fdcad.ui.viewport.view_pane import ViewPane

    host = QWidget()
    made = ViewPane(view, host)
    made._view = view._viewer.CreateView()
    yield made
    made.close_view()
    host.deleteLater()


def _click(pane: Any, *keys: Qt.KeyboardModifier) -> None:
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest

    mods = Qt.KeyboardModifier.NoModifier
    for key in keys:
        mods |= key
    QTest.mouseClick(pane, Qt.MouseButton.LeftButton, mods, QPoint(10, 10))


def test_alt_click_in_a_pane_takes_the_face_behind(view: Any, pane: Any) -> None:
    box = _box()
    _show(view, box)
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))
    _click(pane)
    assert [s.IsSame(_top_face(box)) for s in view.selected()] == [True]
    _click(pane, Qt.KeyboardModifier.AltModifier)
    assert [s.ShapeType() for s in view.selected()] == [TopAbs_FACE]
    assert not view.selected()[0].IsSame(_top_face(box))


def test_shift_click_in_a_pane_adds_to_the_selection(view: Any, pane: Any) -> None:
    _show(view, _box())
    _aim(view, (5.0, 5.0, 10.0), (0.0, 0.0, -1.0))
    _click(pane)
    _aim(view, (10.0, 5.0, 5.0), (-1.0, 0.0, 0.0))
    _click(pane, Qt.KeyboardModifier.ShiftModifier)
    assert len(view.selected()) == 2


def test_a_plane_offered_for_a_sketch_is_picked_in_a_pane(view: Any, pane: Any) -> None:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Pln

    plane = gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
    view.show_planes({"f2": BRepBuilderAPI_MakeFace(plane, -50, 50, -50, 50).Face()})
    _aim(view, (5.0, 5.0, 0.0), (0.0, 0.0, -1.0))
    picked: list[str] = []
    view.plane_picked.connect(picked.append)
    _click(pane)
    assert picked == ["f2"]


# The callers in the main window -------------------------------------------------------


def _bracket_in_view(qtbot: QtBot, window: MainWindow, tmp_path: Path, view: Any) -> DocumentTab:
    """The bracket sample, shown in ``view`` as its tab's 3D view."""
    tab = _open_bracket(qtbot, window, tmp_path)
    report = tab.session.report
    assert report is not None and report.body is not None
    _show(view, report.body.shape)
    tab.viewport = view
    return tab


def _centre(face: Any) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """A point inside ``face`` and its outward normal."""
    from OCP.BRepClass import BRepClass_FaceClassifier
    from OCP.BRepTools import BRepTools
    from OCP.gp import gp_Pnt2d
    from OCP.TopAbs import TopAbs_IN
    from OCP.TopoDS import TopoDS

    from fdcad.core.features.sketch import face_plane

    f = TopoDS.Face(face)
    u0, u1, v0, v1 = BRepTools.UVBounds_s(f)
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    surface = BRepAdaptor_Surface(f)
    plane = face_plane(f)
    assert plane is not None
    for i in range(1, 10):
        for j in range(1, 10):
            u, v = u0 + (u1 - u0) * i / 10, v0 + (v1 - v0) * j / 10
            if BRepClass_FaceClassifier(f, gp_Pnt2d(u, v), 1e-6).State() == TopAbs_IN:
                p = surface.Value(u, v)
                return (p.X(), p.Y(), p.Z()), tuple(plane.normal)  # type: ignore[return-value]
    raise AssertionError("no point inside the face")


def test_paste_on_the_face_under_the_cursor(
    qtbot: QtBot, window: MainWindow, tmp_path: Path, view: Any
) -> None:
    """Ctrl drag a feature onto a face: it was never found, the part is not a face."""
    tab = _bracket_in_view(qtbot, window, tmp_path, view)
    face = face_with_normal(tab, (-1.0, 0.0, 0.0))
    at, normal = _centre(face)
    _aim(view, at, tuple(-n for n in normal))  # type: ignore[arg-type]
    view.part_point_at = lambda pos: None
    window.feature_clipboard.ask_keep = lambda n: False
    count = len(tab.session.document.features)
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        assert window.feature_clipboard.drop_at(QPointF(10, 10), "f8")
    assert len(tab.session.document.features) == count + 2


def test_right_click_selects_the_face_under_the_cursor(
    qtbot: QtBot, window: MainWindow, tmp_path: Path, view: Any
) -> None:
    tab = _bracket_in_view(qtbot, window, tmp_path, view)
    face = face_with_normal(tab, (-1.0, 0.0, 0.0))
    at, normal = _centre(face)
    _aim(view, at, tuple(-n for n in normal))  # type: ignore[arg-type]
    window.context_menus.view_menu(tab, QPointF(10, 10))
    assert len(tab.selection) == 1 and tab.selection[0].IsSame(face)


def test_select_other_lists_faces_and_edges(
    qtbot: QtBot, window: MainWindow, tmp_path: Path, view: Any
) -> None:
    from fdcad.ui.viewport.select_other import open_select_other

    tab = _bracket_in_view(qtbot, window, tmp_path, view)
    face = face_with_normal(tab, (-1.0, 0.0, 0.0))
    at, normal = _centre(face)
    _aim(view, at, tuple(-n for n in normal))  # type: ignore[arg-type]
    popup = open_select_other(window, tab, QPointF(10, 10))
    assert popup is not None
    rows = popup.candidates
    assert rows[0].kind == "face" and rows[0].payload.IsSame(face)
    assert all(r.payload.ShapeType() in PARTS for r in rows if r.kind != "plane")


def test_a_circle_of_a_sketch_is_drawn_round(view: Any) -> None:
    """The kernel's usual 20 degrees for one line showed it as a polygon."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.gp import gp_Ax2, gp_Circ

    around = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
    circle = BRepBuilderAPI_MakeEdge(gp_Circ(around, 30.0)).Edge()
    _show(view, _box())
    view.show_sketches([circle])
    view.show_references([circle])
    for item in (view._sketches[0], view._reference_items[0]):
        assert item.Attributes().DeviationAngle() < 0.06


# Edges beside the face under the cursor (D2967) ---------------------------------------


def _step() -> TopoDS_Shape:
    """A block with a step: an inner corner along Y at X 5, Z 10."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse

    return BRepAlgoAPI_Fuse(_box(), BRepPrimAPI_MakeBox(5.0, 10.0, 20.0).Shape()).Shape()


def _side(shape: TopoDS_Shape, kind: Any, at: tuple[float, float, float]) -> TopoDS_Shape:
    """The face, edge or corner of ``shape`` whose middle is ``at``."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopExp import TopExp_Explorer

    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        props = GProp_GProps()
        if kind == TopAbs_FACE:
            BRepGProp.SurfaceProperties_s(explorer.Current(), props)
        else:
            BRepGProp.LinearProperties_s(explorer.Current(), props)
        p = props.CentreOfMass()
        if p.Distance(gp_Pnt(*at)) < 1e-6:
            return explorer.Current()
        explorer.Next()
    raise AssertionError(f"nothing at {at}")


class _Listed:
    """A context that detected ``shapes`` of ``part``, nearest first. Picking along a ray
    has no width, so the order found six pixels beside an edge is given here."""

    def __init__(self, part: Any, shapes: list[TopoDS_Shape]) -> None:
        from OCP.StdSelect import StdSelect_BRepOwner

        self.owners = [StdSelect_BRepOwner(s, part, 5) for s in shapes]
        self.at, self.last = 0, 0

    def HasDetected(self) -> bool:  # noqa: N802
        return bool(self.owners)

    def DetectedOwner(self) -> Any:  # noqa: N802
        return self.owners[self.last]

    def InitDetected(self) -> None:  # noqa: N802
        self.at = 0

    def MoreDetected(self) -> bool:  # noqa: N802
        return self.at < len(self.owners)

    def NextDetected(self) -> None:  # noqa: N802
        self.at += 1

    def DetectedCurrentOwner(self) -> Any:  # noqa: N802
        return self.owners[self.at]

    def MainSelector(self) -> Any:  # noqa: N802
        return self

    def NbPicked(self) -> int:  # noqa: N802
        return len(self.owners)

    def Picked(self, rank: int) -> Any:  # noqa: N802
        return self.owners[rank - 1]

    def PickedPoint(self, rank: int) -> int:  # noqa: N802
        return rank

    def HilightNextDetected(self, _view: Any, _redraw: bool) -> None:  # noqa: N802
        self.last = (self.last + 1) % len(self.owners)


@pytest.fixture
def hidden(monkeypatch: pytest.MonkeyPatch) -> set[int]:
    """The ranks of the picks that are out of sight; all are in sight at first."""
    from fdcad.ui.viewport import near_edge

    ranks: set[int] = set()
    monkeypatch.setattr(near_edge, "in_sight", lambda _s, _p, _v, point: point not in ranks)
    return ranks


def _prefer(context: _Listed, part: Any) -> bool:
    from fdcad.ui.viewport.near_edge import prefer

    return prefer(context, part, None, lambda: setattr(context, "last", 0))


def test_an_inner_corner_is_picked_from_beside_it(hidden: set[int]) -> None:
    """Both faces of an inner corner lie nearer the eye than its edge, so the edge could
    only be picked on the one pixel it is drawn on."""
    step = _step()
    part = AIS_ColoredShape(step)
    tread = _side(step, TopAbs_FACE, (7.5, 5.0, 10.0))
    inner = _side(step, TopAbs_EDGE, (5.0, 5.0, 10.0))
    context = _Listed(part, [tread, inner])
    assert _prefer(context, part)
    assert context.DetectedOwner().Shape().IsSame(inner)
    hidden.add(2)
    context = _Listed(part, [tread, inner])
    assert not _prefer(context, part)
    assert context.DetectedOwner().Shape().IsSame(tread)


def test_an_edge_behind_the_face_is_not_picked(hidden: set[int]) -> None:
    """Only the edges of the face in front count, not those behind it, and an item that
    is no face, or of something else in the view, stays as the kernel found it."""
    step = _step()
    part = AIS_ColoredShape(step)
    top = _side(step, TopAbs_FACE, (2.5, 5.0, 20.0))
    behind = _side(step, TopAbs_EDGE, (0.0, 5.0, 0.0))
    context = _Listed(part, [top, behind])
    assert not _prefer(context, part)
    assert context.DetectedOwner().Shape().IsSame(top)
    assert not _prefer(_Listed(part, [behind, top]), part)
    other = AIS_ColoredShape(_box())
    assert not _prefer(_Listed(other, [top, behind]), part)
    assert not _prefer(_Listed(part, []), part)


def _sees(view: Any, at: tuple[float, float, float], eye: tuple[float, float, float]) -> bool:
    """True when the part's point ``at`` can be seen from the direction ``eye``."""
    from fdcad.ui.viewport.near_edge import in_sight

    view._view.SetProj(*eye)
    return in_sight(view._context.MainSelector(), view._part, view._view, gp_Pnt(*at), 0.1)


def test_the_far_rim_and_seam_of_a_round_wall_are_out_of_sight(view: Any) -> None:
    """They are edges of the wall under the cursor, and were picked through it."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder

    _show(view, BRepPrimAPI_MakeCylinder(10.0, 20.0).Shape())
    front = (0.0, -1.0, 0.4)  # from the front and a little above
    assert _sees(view, (0, -10, 0), front) and _sees(view, (0, -10, 20), front)
    assert _sees(view, (0, 10, 20), front)  # the far side of the top rim
    assert not _sees(view, (0, 10, 0), front)  # the far side of the bottom rim
    assert _sees(view, (10, 0, 10), (1.0, -0.5, 0.0))  # the seam, at X
    assert not _sees(view, (10, 0, 10), (-1.0, -0.5, 0.0))
    view._view.Camera().SetProjectionType(Graphic3d_Camera.Projection_e.Projection_Perspective)
    assert not _sees(view, (0, 10, 0), front) and _sees(view, (0, -10, 0), front)


def test_the_rims_of_a_hole_and_the_seam_of_a_ring_in_sight(view: Any) -> None:
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeTorus

    block = BRepPrimAPI_MakeBox(gp_Pnt(-20, -20, 0), gp_Pnt(20, 20, 10)).Shape()
    _show(view, BRepAlgoAPI_Cut(block, BRepPrimAPI_MakeCylinder(10.0, 10.0).Shape()).Shape())
    above = (0.0, -0.5, 1.0)
    assert _sees(view, (0, 10, 10), above) and _sees(view, (0, -10, 10), above)
    assert _sees(view, (0, 10, 0), above)  # the bottom rim, through the hole
    assert not _sees(view, (0, -10, 0), above)  # behind the near wall of the block
    _show(view, BRepPrimAPI_MakeTorus(20.0, 5.0).Shape())
    assert _sees(view, (25, 0, 0), (1.0, 0.0, 0.2))  # the outer seam
    assert not _sees(view, (25, 0, 0), (-1.0, 0.0, 0.2))
    assert not _sees(view, (15, 0, 0), (1.0, 0.0, 0.0))  # inside, behind the ring


def test_a_part_that_an_edit_emptied_keeps_the_view(
    view: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D3050: deleting the first feature turned the camera to its sketch, and Undo brought
    the part back half outside the view."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    line = BRepBuilderAPI_MakeEdge(gp_Pnt(0, 0, 0), gp_Pnt(9, 0, 0)).Edge()
    fits: list[bool] = []
    monkeypatch.setattr(view, "fit_all", lambda remember=True: fits.append(remember))
    view.show_sketches([line])
    assert fits == [False]  # nothing was built yet: frame the sketch
    view.show_part(_box())
    assert fits == [False, False]  # the first body
    view.show_part(None)
    view.show_sketches([line])
    assert fits == [False, False]
