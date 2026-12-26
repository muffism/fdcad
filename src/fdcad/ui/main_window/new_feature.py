"""Starting Extrude, Extruded Cut, Revolve and Revolved Cut (W2, feature first).

1. A finished sketch that no feature uses is selected: the property panel opens on it.
2. A plane or flat face is selected, or nothing is: a sketch starts for the
   feature (asking for a plane if needed). Exit Sketch opens the panel on it.
3. Nothing is selected and the part has exactly one unused sketch: it is used.

When the panel opens, the 3D view turns to a trimetric angle if it looks straight
at the sketch, so that the depth can be seen (W2.4, D2932).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from fdcad.core.document.dependencies import referenced_ids
from fdcad.core.document.model import Document, Feature, Param
from fdcad.core.sketch.model import Line, sketch_from_data
from fdcad.core.units import UnitSystem
from fdcad.ui import strings
from fdcad.ui.main_window.visibility import unused_sketches
from fdcad.ui.viewport.views import Vec3

if TYPE_CHECKING:
    from fdcad.core.sketch.profiles import SketchPlane
    from fdcad.ui.main_window.window import DocumentTab, MainWindow

#: Eye direction and up vector of the view used while a feature panel is open.
TRIMETRIC = ((0.56, 0.42, 0.72), (0.0, 1.0, 0.0))


#: Looking closer than this to straight at a sketch (cosine, 20 degrees), an extrusion
#: from it shows no depth.
STRAIGHT_AT = 0.94


def shows_depth(eye: Vec3, normal: Vec3) -> bool:
    """True when a view from ``eye`` sees the height of something built on the plane."""
    along = sum(a * b for a, b in zip(eye, normal, strict=True))
    return abs(along) < STRAIGHT_AT * math.hypot(*eye) * math.hypot(*normal)


def trimetric_from(eye: Vec3) -> tuple[Vec3, Vec3]:
    """The trimetric view from the side the user looks at, so that a sketch on a back,
    left or bottom face does not end up behind the part."""
    (x, y, z), up = TRIMETRIC
    n = math.hypot(*eye) or 1.0
    sx, sy, sz = (-1.0 if c / n < -0.5 else 1.0 for c in eye)
    return (sx * x, sy * y, sz * z), up


def feature_name(doc: Document, ftype: str, operation: str) -> str:
    """Next free name such as "Extrude 1" or "Revolve Cut 2" (D11, D110)."""
    from fdcad.core.features.names import default_name

    return default_name(doc, ftype, operation)


def lone_centerline(sketch: Feature) -> str | None:
    """The sketch's only centerline, or None when it has none or several (W6.3)."""
    model = sketch_from_data(sketch.data)
    lines = [e.id for e in model.entities.values() if isinstance(e, Line) and e.construction]
    return lines[0] if len(lines) == 1 else None


def new_feature(doc: Document, sketch: Feature, ftype: str, operation: str) -> Feature:
    """A new extrude or revolve on ``sketch`` with default values."""
    inch = doc.units is UnitSystem.IN
    # An extruded cut from a sketch on a face goes into the part, against the face
    # normal. A revolve's Reverse only changes which way it turns (bug hunt E8).
    plane = sketch.refs.get("plane")
    on_face = isinstance(plane, dict) and "kind" in plane
    into = ftype == "extrude" and operation == "cut" and on_face
    params: dict[str, Any] = {"operation": operation, "reverse": into}
    refs: dict[str, Any] = {"sketch": {"feature": sketch.id}}
    if ftype == "extrude":
        params["end_condition"] = "blind"
        params["depth"] = Param("0.5", 12.7) if inch else Param("10", 10.0)
    else:
        params["direction"] = "one_direction"
        params["angle"] = Param("360", 2 * math.pi)
        axis = lone_centerline(sketch)
        if axis is not None:
            refs["axis"] = {"sketch_entity": axis}
    return Feature(
        doc.new_feature_id(), ftype, feature_name(doc, ftype, operation), params=params, refs=refs
    )


def lies_behind(shape: Any, origin: Vec3, normal: Vec3) -> bool:
    """True when ``shape`` is behind the plane (all but a hundredth), by its box."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    if box.IsVoid():
        return False
    lo, hi = box.CornerMin(), box.CornerMax()
    pairs = ((lo.X(), hi.X()), (lo.Y(), hi.Y()), (lo.Z(), hi.Z()))
    ends = [
        [(value - o) * n for value in pair]
        for pair, o, n in zip(pairs, origin, normal, strict=True)
    ]
    near, far = sum(max(e) for e in ends), sum(min(e) for e in ends)
    return bool(far < -1e-3 and near < 0.01 * -far)  # the box of a meshed part has some air


def _length(doc: Document, mm: float, inch: float) -> Param:
    return Param(f"{inch:g}", inch * 25.4) if doc.units is UnitSystem.IN else Param(f"{mm:g}", mm)


def phase2_feature(doc: Document, ftype: str, operation: str) -> Feature:
    """A new Phase 2 feature (fillet, chamfer, shell, draft, sweep, loft) with defaults.

    Settings kept from the last accepted feature of the type in this session come
    first (PHASE2_SPEC P2.4 item 1).
    """
    from fdcad.ui.property_panel.forms.base import remembered

    params: dict[str, Any] = {}
    if ftype in ("sweep", "loft"):
        params["operation"] = operation
    if ftype == "fillet":
        params.update({"fillet_type": "constant", "radius": _length(doc, 2.0, 0.1)})
    elif ftype == "draft":
        params["angle"] = Param("1", math.radians(1))
    elif ftype == "shell":
        params["thickness"] = _length(doc, 1.0, 0.05)
    elif ftype == "sweep":
        params["corners"] = "mitre"  # Smooth breaks at a sharp corner of the path (D2969)
    elif ftype == "chamfer":
        params.update({"chamfer_type": "distance_distance", "distance": _length(doc, 1.0, 0.05)})
    from fdcad.ui.main_window.phase4_features import phase4_defaults

    params.update(phase4_defaults(doc, ftype))
    params.update(remembered(ftype))
    return Feature(doc.new_feature_id(), ftype, feature_name(doc, ftype, operation), params=params)


def leave_sketch(window: MainWindow) -> bool:
    """Close the open sketch and keep it, as Exit Sketch does. False when it stays open,
    for example because a value is wrong; the sketch says why."""
    mode = window.sketch_mode
    if mode is None:
        return True
    if mode.picker.active:  # a plane clicked now is for the command that starts
        mode.picker.finish()
    if not mode.is_open:
        return True
    mode.after_accept = None
    return bool(mode.accept())


def _is_outline(sketch: Feature) -> bool | None:
    """True for a sketch whose curves close, False for one with loose ends such as a path,
    None for one with no curves."""
    from fdcad.core.sketch.model import Point
    from fdcad.core.sketch.open_ends import open_end_points

    model = sketch_from_data(sketch.data)
    if not any(not isinstance(e, Point) and not e.construction for e in model.entities.values()):
        return None
    return not open_end_points(model)


def _one_circle(sketch: Feature) -> bool:
    """True for a sketch with exactly one circle, which is what a helix winds round."""
    from fdcad.core.sketch.model import Circle

    curves = sketch_from_data(sketch.data).entities.values()
    return sum(isinstance(e, Circle) and not e.construction for e in curves) == 1


def _unused_curves(doc: Document) -> list[str]:
    """Curves, such as a helix, that no feature uses yet, in tree order."""
    from fdcad.ui.property_panel.forms.curve_forms import CURVE_TYPES

    used = {fid for f in doc.features for ref in f.refs.values() for fid in referenced_ids(ref)}
    return [
        f.id
        for f in doc.features
        if f.type in CURVE_TYPES and not f.suppressed and f.id not in used
    ]


def seed_sketches(doc: Document, feature: Feature, selected: list[str]) -> None:
    """Give a new feature the sketches it most likely is for: those selected in the tree,
    else those no feature uses yet (D2963). A sweep takes the closed one as its profile and
    the open one or an unused curve as its path, a loft every closed one, a pipe the only
    one, a helix the only circle. Nothing is guessed when it is not clear which one is
    meant."""
    from fdcad.ui.body_tools.forms import form_for
    from fdcad.ui.property_panel.forms.base import FORMS

    wanted = [f.id for f in doc.features if f.type == "sketch" and f.id in selected]
    free = unused_sketches(doc)
    if feature.type in ("sweep", "loft"):
        # The sketch just drawn is still selected, so the free ones make up what it lacks.
        ids = [f.id for f in doc.features if f.id in wanted or f.id in free]
        kinds = {sid: _is_outline(doc.feature(sid)) for sid in ids}
        for name, closed in (("profile", True), ("path", False)):
            meant = [sid for sid in ids if kinds[sid] is closed]
            chosen = [sid for sid in meant if sid in wanted]
            if feature.type == "sweep":
                one = chosen or meant
                if len(one) == 1:
                    feature.refs[name] = {"feature": one[0]}
            elif closed and len(meant) > 1:
                several = chosen if len(chosen) > 1 else meant
                feature.refs["profiles"] = [{"feature": sid} for sid in several]
        if feature.type == "sweep" and False not in kinds.values():
            curves = _unused_curves(doc)
            if len(curves) == 1:
                feature.refs["path"] = {"feature": curves[0]}
        return
    ids = wanted or free
    if feature.type == "pipe" and len(ids) == 1:
        feature.refs["path"] = {"feature": ids[0]}
    if feature.type == "helix":
        circles = [sid for sid in ids if _one_circle(doc.feature(sid))]
        if len(circles) == 1:
            feature.refs["sketch"] = {"feature": circles[0]}
        return
    layout = getattr(FORMS.get(feature.type), "layout", ())
    body_tool = form_for(feature.type)
    fields = [f for g in layout for f in g.fields]
    fields += body_tool.fields() if body_tool is not None else []
    needs = any(f.name == "sketch" and f.kind == "sketch" and not f.optional for f in fields)
    if needs and ids:
        feature.refs["sketch"] = {"feature": ids[-1]}


class FeatureFlow:
    """Runs the feature commands for the main window."""

    def __init__(self, window: MainWindow) -> None:
        self.window = window

    def insert(self, ftype: str, operation: str) -> None:
        """Start a feature the way W2 describes."""
        w = self.window
        tab = w.current
        mode = w.sketch_mode
        if tab is None or w.tree is None or w.panel is None or mode is None:
            return
        if mode.picker.active:
            mode.picker.finish()
        if ftype not in ("extrude", "revolve"):
            self.open_direct(tab, ftype, operation)
            return
        if mode.is_open:
            # Pressing a feature while sketching exits the sketch and uses it.
            assert mode.canvas is not None
            sid = mode.canvas.edit.feature.id
            mode.after_accept = None
            if not mode.accept():
                return
            self.open_panel(tab, sid, ftype, operation)
            return
        doc = tab.session.document
        selected = w.tree.selected_id()
        # A selected sketch is used as it is, even one another feature already uses.
        if selected is not None and doc.feature(selected).type == "sketch":
            self.open_panel(tab, selected, ftype, operation)
            return
        if not self._plane_or_face_selected(tab, selected):
            unused = unused_sketches(doc)
            if len(unused) == 1:
                self.open_panel(tab, unused[0], ftype, operation)
                return
        w.status.setText(strings.SKETCH_FOR_FEATURE)

        def sketched(sid: str) -> None:
            self.open_panel(tab, sid, ftype, operation)

        mode.start(after_accept=sketched)

    @staticmethod
    def _plane_or_face_selected(tab: DocumentTab, selected: str | None) -> bool:
        from fdcad.ui.main_window.plane_pick import flat_face

        if selected is not None and tab.session.document.feature(selected).type in (
            "plane",
            "ref_plane",
        ):
            return True
        return flat_face(tab) is not None

    def open_panel(self, tab: DocumentTab, sketch_id: str, ftype: str, operation: str) -> None:
        """Open the property panel for a new feature on ``sketch_id``."""
        from fdcad.ui.main_window.sketch_mode import plane_of_feature

        w = self.window
        if w.panel is None:
            return
        doc = tab.session.document
        feature = new_feature(doc, doc.feature(sketch_id), ftype, operation)
        plane = plane_of_feature(tab, doc.feature(sketch_id))
        report = tab.session.report
        body = report.body if report is not None else None
        cut = ftype == "extrude" and operation == "cut"
        if cut and body is not None and plane is not None:
            # From a plane with the whole part behind it, the cut starts into the part too,
            # as from a face (D3004). It cut nothing and said so only after OK.
            behind = lies_behind(body.shape, plane.origin, plane.normal)
            feature.params["reverse"] = feature.params["reverse"] or behind
        w.panel.begin(tab.session, feature, is_new=True, preset=True)  # TR326
        w._left_tab(1)
        self.trimetric(tab, plane)

    def open_direct(self, tab: DocumentTab, ftype: str, operation: str) -> None:
        """Open the panel for a Phase 2 feature; the current selection becomes its picks."""
        w = self.window
        if w.panel is None or not leave_sketch(w):
            return
        doc = tab.session.document
        selection = list(getattr(tab, "selection", []))
        feature = phase2_feature(doc, ftype, operation)
        chosen = w.tree.selected_features() if w.tree is not None else []
        seed_sketches(doc, feature, chosen)
        w.panel.begin(tab.session, feature, is_new=True, preset=True)  # TR326
        w._left_tab(1)
        report = tab.session.report
        form = getattr(w.panel, "form", None)
        if form is not None and selection and report is not None and report.body is not None:
            form.take_shapes(report.body, selection)

    def trimetric(self, tab: DocumentTab, plane: SketchPlane | None = None) -> bool:
        """Turn the view so the depth shows, unless it shows already in the user's own
        view or the user moved it since the sketch."""
        mode = self.window.sketch_mode
        viewport = tab.viewport
        look = getattr(viewport, "look", None)
        moved = mode is not None and getattr(viewport, "nav_count", 0) != mode.exit_nav
        if look is None or moved:
            return False
        pose = getattr(viewport, "eye_up", lambda: None)()
        if pose is not None and plane is not None and shows_depth(pose[0], plane.normal):
            report = tab.session.report
            if report is None or report.body is None:
                viewport.fit_next_preview = True  # only the sketch was framed so far
            return False
        look(*(TRIMETRIC if pose is None else trimetric_from(pose[0])))
        if hasattr(viewport, "fit_next_preview"):
            viewport.fit_next_preview = True  # the preview grows off the sketch: frame it
        return True
