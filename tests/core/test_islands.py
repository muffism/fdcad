"""Suction cups and floating islands (TR409, D1213)."""

from __future__ import annotations

import pytest
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt, gp_Quaternion, gp_Trsf, gp_Vec
from OCP.TopoDS import TopoDS_Shape

from fdcad.core.features.solids import compound
from fdcad.core.io import fdef
from fdcad.core.printing.islands import find
from fdcad.core.printing.orientation import moved
from fdcad.core.rebuild.engine import RebuildEngine
from fdcad.samples.make import SAMPLE_DIR


def test_an_upside_down_cup_is_found() -> None:
    block = BRepPrimAPI_MakeBox(30, 30, 20).Shape()
    hollow = BRepPrimAPI_MakeBox(gp_Pnt(5, 5, 0), 20, 20, 15).Shape()  # open at the bed
    cup = BRepAlgoAPI_Cut(block, hollow).Shape()
    found = find(cup)
    assert found.cups == 1
    assert found.deepest == pytest.approx(15, abs=0.5)
    x, y, _z = found.cup_points[0]
    assert 5 < x < 25 and 5 < y < 25


def test_a_cup_with_a_side_vent_drains() -> None:
    block = BRepPrimAPI_MakeBox(30, 30, 20).Shape()
    hollow = BRepPrimAPI_MakeBox(gp_Pnt(5, 5, 0), 20, 20, 15).Shape()
    vent = BRepPrimAPI_MakeBox(gp_Pnt(12, 0, 0), 6, 10, 15).Shape()  # a slot to the side
    cut = BRepAlgoAPI_Cut(BRepAlgoAPI_Cut(block, hollow).Shape(), vent).Shape()
    assert find(cut).cups == 0


def test_floating_islands() -> None:
    base = BRepPrimAPI_MakeBox(40, 10, 5).Shape()
    bridge = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 5), 40, 10, 5).Shape()
    plain = find(BRepAlgoAPI_Fuse(base, bridge).Shape())
    assert plain.islands == [] and plain.cups == 0
    # A tab sticking out below a high arm starts in mid air.
    post = BRepPrimAPI_MakeBox(10, 10, 30).Shape()
    arm = BRepPrimAPI_MakeBox(gp_Pnt(10, 0, 20), 30, 10, 10).Shape()
    tab = BRepPrimAPI_MakeBox(gp_Pnt(30, 0, 15), 5, 10, 5).Shape()
    shape = BRepAlgoAPI_Fuse(BRepAlgoAPI_Fuse(post, arm).Shape(), tab).Shape()
    found = find(shape)
    assert len(found.islands) == 1
    assert found.islands[0][2] == pytest.approx(15, abs=0.1)


def _sample(name: str, down: tuple[float, float, float] = (0.0, 0.0, -1.0)) -> TopoDS_Shape:
    """The body of a sample part, turned so ``down`` points at the bed."""
    body = RebuildEngine().rebuild(fdef.load(SAMPLE_DIR / f"{name}.fdprt")).body
    assert body is not None
    turn = gp_Trsf()
    turn.SetRotation(gp_Quaternion(gp_Vec(*down), gp_Vec(0.0, 0.0, -1.0)))
    return moved(body.shape, turn)


@pytest.mark.parametrize("down", [(0, 0, -1), (1, 0, 0), (0, 1, 0)])
def test_a_box_with_round_edges_has_no_islands(down: tuple[float, float, float]) -> None:
    """An open box that stands on its floor was said to have 93 floating islands: the long
    narrow triangles of its round edges were sampled too far apart."""
    found = find(_sample("enclosure", down))
    assert found.islands == [] and found.cups == 0


def test_a_box_with_round_edges_upside_down_is_one_cup() -> None:
    found = find(_sample("enclosure", (0, 0, 1)))
    assert found.cups == 1 and found.deepest == pytest.approx(38, abs=0.1)


@pytest.mark.parametrize("name", ["piped_frame", "sheet_metal_bracket", "turned_shaft"])
def test_round_parts_that_rise_from_the_bed_have_no_islands(name: str) -> None:
    assert find(_sample(name)).islands == []


def test_a_body_that_rests_on_another_is_no_island() -> None:
    low = BRepPrimAPI_MakeBox(20, 20, 5).Shape()
    resting = BRepPrimAPI_MakeBox(gp_Pnt(5, 5, 5), 10, 10, 5).Shape()
    floating = BRepPrimAPI_MakeBox(gp_Pnt(5, 5, 5.4), 10, 10, 5).Shape()
    assert find(compound([low, resting])).islands == []
    assert find(compound([low, floating])).islands == [pytest.approx((10, 10, 5.4), abs=4)]
