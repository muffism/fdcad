"""The validity check gives one answer for one shape (IDEAS 82, D2983)."""

from __future__ import annotations

from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS_Shape, TopoDS_Shell, TopoDS_Solid

from fdcad.core.features.solids import solids
from fdcad.core.occ import is_valid_shape
from fdcad.core.rebuild.runner import rebuild
from fdcad.core.sketch.model import Sketch
from fdcad.core.sketch.text import SketchText
from tests.core.features.test_features import add_extrude, add_sketch, plate
from tests.core.features.test_hole import face_ref

CORE = Path(__file__).resolve().parents[2] / "src" / "fdcad" / "core"


def _letters() -> TopoDS_Shape:
    doc, ext = plate()
    sketch = Sketch()
    sketch.texts.append(SketchText("t1", "B2", x=3.0, y=20.0, height=8.0, bold=True))
    boss = add_extrude(doc, add_sketch(doc, sketch, face_ref(doc, ext, "cap/end")), 1.0)
    body = rebuild(doc)[boss].body
    assert body is not None
    return body.shape


def test_a_good_shape_is_never_called_broken() -> None:
    """The kernel's parallel check failed this 5 to 10 times in 1000 on a 12 thread PC."""
    shape = _letters()
    assert all(is_valid_shape(shape) for _ in range(1000))


def test_a_solid_with_a_face_missing_is_broken() -> None:
    builder, shell, solid = BRep_Builder(), TopoDS_Shell(), TopoDS_Solid()
    builder.MakeShell(shell)
    faces = TopExp_Explorer(solids(_letters())[0], TopAbs_FACE)
    faces.Next()  # leave the first one out
    while faces.More():
        builder.Add(shell, faces.Current())
        faces.Next()
    shell.Closed(True)
    builder.MakeSolid(solid)
    builder.Add(solid, shell)
    assert not is_valid_shape(solid)


def test_only_one_place_asks_for_the_parallel_check() -> None:
    found = [
        path.name
        for path in sorted(CORE.rglob("*.py"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if "BRepCheck_Analyzer(" in line and ", True, True)" in line
    ]
    assert found == ["occ.py"]
