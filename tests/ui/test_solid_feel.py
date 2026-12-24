"""What a person building a part sees in the Features tab: prompts, what a command takes
from the selection, and what is selected after OK (D2961 to D2969)."""

from __future__ import annotations

import itertools
from typing import Any

import pytest
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Line
from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Feature, Param
from fdcad.core.features.base import FeatureError, Fix
from fdcad.core.features.modify import edges_of
from fdcad.core.features.preview import PreviewGeometry, pick_request
from fdcad.core.sketch.model import Line, Sketch
from fdcad.ui.body_tools.form_widget import PickBox
from fdcad.ui.main_window.feature_dims import model_dimensions
from fdcad.ui.main_window.new_feature import FeatureFlow, seed_sketches
from fdcad.ui.main_window.visibility import sketch_users, unused_sketches
from fdcad.ui.main_window.window import DocumentTab, MainWindow
from fdcad.ui.property_panel.forms.base import REMEMBERED, remembered
from fdcad.ui.session import DocumentSession
from fdcad.ui.tree.row_icons import icon_name
from fdcad.ui.viewport.value_labels import feature_labels
from tests.core.features.phase3_parts import add_sketch, block_with_hole_and_boss
from tests.core.features.test_features import plate
from tests.ui.test_body_tools import _hole_wall, _open
from tests.ui.test_revolve_edge_axis import _folders, window

__all__ = ["_folders", "window"]


@pytest.mark.parametrize(
    ("message", "asks"),
    [
        ("Mirror 1: pick a plane in the view.", "Pick a plane in the view."),
        (
            "Mirror 1: no edges are picked. Pick edges in the view.",
            "Pick edges in the view.",
        ),
        ("Mirror 1: a vertex has no direction. Pick a plane.", ""),
        ("Mirror 1 failed: the copies do not touch the part.", ""),
    ],
)
def test_an_error_that_only_asks_for_a_pick_is_told_apart(message: str, asks: str) -> None:
    assert pick_request("Mirror 1", FeatureError(message)) == asks
    wrong = FeatureError(message, fixes=[Fix("Do it", "set_param", {})])
    assert pick_request("Mirror 1", wrong) == ""
    assert pick_request("Mirror 1", FeatureError(message, highlight=["f6/side/e4"])) == ""


@pytest.mark.parametrize(
    ("command", "asks"),
    [
        ("feature.circular_pattern", "Pick an axis in the view."),
        ("feature.linear_pattern", "Pick a direction in the view."),
        ("feature.mirror", "Pick a plane in the view."),
        ("feature.delete_face", "Pick one or more faces in the view."),
        ("feature.corner_relief", "Pick edges in the view."),
    ],
)
def test_a_new_command_asks_for_its_pick_without_red(
    qtbot: QtBot, window: MainWindow, command: str, asks: str
) -> None:
    """These opened with a red title and a red error card before anything was done (D2962)."""
    tab, _ids = _open(qtbot, window)
    count = len(tab.session.document.features)
    window.commands.actions[command].trigger()
    panel = window.panel
    assert panel is not None
    qtbot.waitUntil(lambda: panel.message.text() == asks, timeout=20000)
    assert not panel.incomplete and panel.failure.isHidden() and not panel.message.isHidden()
    panel.accept()  # OK keeps asking: it neither adds a feature nor says that one failed
    assert panel.is_editing and panel.message.text() == asks
    assert len(tab.session.document.features) == count
    panel.reject()


@pytest.mark.parametrize("command", ["feature.circular_pattern", "feature.delete_face"])
def test_ok_takes_a_pick_that_the_last_preview_did_not_know(
    qtbot: QtBot, window: MainWindow, command: str
) -> None:
    """A preview begun before the pick came back after it and said that nothing is picked,
    so OK pressed at once did nothing."""
    tab, _ids = _open(qtbot, window)
    count = len(tab.session.document.features)
    window.preview._timer.setInterval(60000)  # the preview of the pick has not begun
    window.commands.actions[command].trigger()
    panel = window.panel
    assert panel is not None and window.preview.is_running
    form: Any = panel.body_form or panel.form
    form.take_pick([_hole_wall(tab)])
    qtbot.waitUntil(lambda: not window.preview.is_running, timeout=20000)
    panel.accept()
    assert len(tab.session.document.features) == count + 1, panel.message.text()


def test_an_edited_feature_without_its_pick_is_an_error(qtbot: QtBot, window: MainWindow) -> None:
    """Taking the pick out of a finished feature breaks it, so that stays red."""
    tab, _ids = _open(qtbot, window)
    window.commands.actions["feature.circular_pattern"].trigger()
    panel = window.panel
    assert panel is not None
    form: Any = panel.body_form
    form.take_pick([_hole_wall(tab)])
    panel.is_new = False
    axis = next(w for w in form.widgets.values() if isinstance(w, PickBox) and w.refs())
    axis.clear_all()
    axis.changed.emit()
    qtbot.waitUntil(lambda: panel.incomplete, timeout=20000)
    assert not panel.failure.isHidden() and panel.message.text() == ""
    panel.reject()


def test_a_pattern_takes_the_tree_row_and_the_face_selected_before(
    qtbot: QtBot, window: MainWindow
) -> None:
    """The feature selected in the tree is the one to copy, the round face selected in the
    view is the axis, and the new pattern is selected after OK (D2963)."""
    tab, ids = _open(qtbot, window)
    tree, panel = window.tree, window.panel
    assert tree is not None and panel is not None
    tree.select(ids["boss"])
    tab.selection = [_hole_wall(tab)]
    window.commands.actions["feature.circular_pattern"].trigger()
    form: Any = panel.body_form
    assert form.widgets["features"].value() == [{"feature": ids["boss"]}]
    feature = panel.current_feature()
    assert feature is not None
    assert any(isinstance(r, dict) and r.get("kind") == "face" for r in feature.refs.values())
    panel.values["angle1"].edit.setText("20")
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.accept()
    assert panel.failure.isHidden(), panel.failure.label.text()
    assert tree.selected_features() == [tab.session.document.features[-1].id]


def test_the_quick_bar_goes_when_a_panel_opens(qtbot: QtBot, window: MainWindow) -> None:
    """It covered a field of the panel until the cursor moved away."""
    _tab, ids = _open(qtbot, window)
    assert window.tree is not None and window.panel is not None
    window.show()
    window.tree.select(ids["hole"])
    window.context_bar.for_tree()
    assert window.context_bar.isVisible()
    window.commands.actions["feature.shell"].trigger()
    assert window.panel.is_editing and not window.context_bar.isVisible()
    window.panel.reject()


# Sketches (D2963) ---------------------------------------------------------------------


def _path_sketch(doc: Any, *points: tuple[float, float]) -> str:
    s = Sketch()
    ids = [s.add_point(*p) for p in points]
    for a, b in itertools.pairwise(ids):
        eid = s.new_id()
        s.entities[eid] = Line(eid, a, b)
    return add_sketch(doc, s, {"feature": "f2"})


def test_a_rib_starts_on_the_new_sketch() -> None:
    """It took the first sketch of the part, already used and closed, and opened red."""
    doc, _ids = block_with_hole_and_boss()
    line = _path_sketch(doc, (20, 0), (40, 10))
    rib = Feature("new", "rib", "Rib 1")
    seed_sketches(doc, rib, [])
    assert rib.refs["sketch"] == {"feature": line}
    used = next(f.id for f in doc.features if f.type == "sketch")
    seed_sketches(doc, rib, [used])  # one selected in the tree comes first, also a used one
    assert rib.refs["sketch"] == {"feature": used}


def test_a_pipe_starts_with_the_one_sketch_that_is_meant() -> None:
    """D3092: the path drawn a moment ago had to be chosen in the list again."""
    doc, _ids = block_with_hole_and_boss()
    path = _path_sketch(doc, (0, 0), (40, 0), (40, 30))
    pipe = Feature("new", "pipe", "Pipe 1")
    seed_sketches(doc, pipe, [])
    assert pipe.refs == {"path": {"feature": path}}
    second = _path_sketch(doc, (0, 0), (0, 30))
    unclear = Feature("new", "pipe", "Pipe 1")
    seed_sketches(doc, unclear, [])
    assert unclear.refs == {}  # two could be meant, so nothing is guessed
    seed_sketches(doc, unclear, [second])
    assert unclear.refs == {"path": {"feature": second}}


def test_a_helix_starts_with_the_one_circle() -> None:
    """D3092: "With the sketch selected, click Helix and Spiral" left the list empty."""
    doc, _ids = block_with_hole_and_boss()
    _path_sketch(doc, (0, 0), (40, 0), (40, 30))
    ring = Sketch()
    ring.add_circle(0, 0, 10)
    circle = add_sketch(doc, ring, {"feature": "f2"})
    helix = Feature("new", "helix", "Helix 1")
    seed_sketches(doc, helix, [])
    assert helix.refs == {"sketch": {"feature": circle}}
    other = Feature("new", "helix", "Helix 1")
    seed_sketches(doc, other, [circle])
    assert other.refs == {"sketch": {"feature": circle}}


def test_a_sweep_starts_with_the_one_unused_curve() -> None:
    """D3092: the helix made a moment ago had to be found in the path list."""
    doc, _ids = block_with_hole_and_boss()
    ring = Sketch()
    ring.add_circle(0, 0, 10)
    circle = add_sketch(doc, ring, {"feature": "f2"})
    helix = Feature(doc.new_feature_id(), "helix", "Helix 1", refs={"sketch": {"feature": circle}})
    doc.features.append(helix)
    sweep = Feature("new", "sweep", "Sweep 1")
    seed_sketches(doc, sweep, [])
    assert sweep.refs == {"path": {"feature": helix.id}}


def test_a_sweep_and_a_loft_start_with_the_free_sketches() -> None:
    doc, _ids = block_with_hole_and_boss()
    path = _path_sketch(doc, (0, 0), (40, 0), (40, 30))
    outline = Sketch()
    outline.add_circle(0, 0, 3)
    first = add_sketch(doc, outline, {"feature": "f2"})
    sweep = Feature("new", "sweep", "Sweep 1")
    seed_sketches(doc, sweep, [])
    assert sweep.refs == {"profile": {"feature": first}, "path": {"feature": path}}
    loft = Feature("new", "loft", "Loft 1")
    seed_sketches(doc, loft, [])
    assert loft.refs == {}  # one outline is not enough for a loft
    second = add_sketch(doc, outline, {"feature": "f3"})
    seed_sketches(doc, loft, [])
    assert loft.refs["profiles"] == [{"feature": first}, {"feature": second}]
    drawn_last = Feature("new", "loft", "Loft 1")
    seed_sketches(doc, drawn_last, [second])  # still selected, it does not stand alone
    assert drawn_last.refs["profiles"] == [{"feature": first}, {"feature": second}]
    path_last = Feature("new", "sweep", "Sweep 1")
    seed_sketches(doc, path_last, [first])
    assert path_last.refs == {"profile": {"feature": first}, "path": {"feature": path}}
    other = Feature("new", "sweep", "Sweep 1")
    seed_sketches(doc, other, [])
    assert "profile" not in other.refs  # two could be meant, so nothing is guessed


def test_the_sketches_of_a_sweep_count_as_used() -> None:
    """The path stayed drawn over the finished sweep, and the next Extruded Boss took it."""
    doc, _ids = block_with_hole_and_boss()
    path = _path_sketch(doc, (0, 0), (40, 0))
    assert unused_sketches(doc) == [path]
    doc.features.append(Feature("sw", "sweep", "Sweep 1", refs={"path": {"feature": path}}))
    assert unused_sketches(doc) == [] and sketch_users(doc)[path] == "sw"


def test_tree_rows_show_the_icon_of_their_command() -> None:
    """Hole, Rib, Dome and others showed a plain cube."""
    for ftype in ("hole", "rib", "dome", "wrap", "modeled_thread"):
        assert icon_name(Feature("x", ftype, "x")) == f"feature.{ftype}"
    assert icon_name(Feature("x", "no_such_type", "x")) == "tree.body"


# Values that fail -----------------------------------------------------------------------


def _fillet(qtbot: QtBot, window: MainWindow, radius: str) -> DocumentTab:
    tab, ids = _open(qtbot, window)
    report = tab.session.report
    assert report is not None and report.body is not None and window.panel is not None
    edge = next(
        e
        for e in edges_of(report.body.face(f"{ids['boss']}/cap/end"))
        if BRepAdaptor_Curve(e).GetType() == GeomAbs_Line
    )
    window.commands.actions["feature.fillet"].trigger()
    window.panel.form.take_shapes(report.body, [edge])
    window.panel.form.fields["radius"].edit.setText(radius)
    return tab


def test_a_radius_that_failed_is_not_the_next_default(qtbot: QtBot, window: MainWindow) -> None:
    """OK took a radius that could not be built, and the next fillet started with it (D2966)."""
    REMEMBERED.pop("fillet", None)
    tab = _fillet(qtbot, window, "500")
    panel = window.panel
    assert panel is not None
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.accept()
    qtbot.waitUntil(lambda: panel.is_editing, timeout=20000)
    assert panel.form.fields["radius"].edit.text() == "500"  # still there to change
    assert "radius" not in remembered("fillet")
    panel.form.fields["radius"].edit.setText("1.5")
    with qtbot.waitSignal(tab.session.rebuilt, timeout=20000):
        panel.accept()
    assert remembered("fillet")["radius"].value == pytest.approx(1.5)
    REMEMBERED.pop("fillet", None)


def test_the_typed_field_stays_in_place_when_the_failure_shows(
    qtbot: QtBot, window: MainWindow
) -> None:
    """The red box came in above the fields and pushed the one being typed in down, off the
    panel in a small window (D2965)."""
    window.resize(1200, 700)
    window.show()
    _fillet(qtbot, window, "1")
    panel = window.panel
    assert panel is not None
    edit = panel.form.fields["radius"].edit
    edit.setFocus()
    qtbot.waitUntil(edit.hasFocus, timeout=5000)
    qtbot.waitUntil(lambda: panel.groups_box.updatesEnabled(), timeout=5000)
    panel.groups_scroll.ensureWidgetVisible(edit)
    before = edit.mapTo(panel, edit.rect().topLeft()).y()
    edit.setText("500")
    qtbot.waitUntil(lambda: not panel.failure.isHidden(), timeout=20000)
    qtbot.waitUntil(lambda: panel.groups_box.updatesEnabled(), timeout=5000)
    after = edit.mapTo(panel, edit.rect().topLeft()).y()
    room = panel.groups_scroll.geometry()
    assert after == before or after == room.bottom() - edit.height() + 1 or after == room.top()
    panel.reject()


def test_no_sideways_bar_while_the_rows_are_fitted(qtbot: QtBot, window: MainWindow) -> None:
    """The rows of a panel that opens are too wide for a moment, and the bar flashed."""
    _tab, ids = _open(qtbot, window)
    panel = window.panel
    assert panel is not None
    window.edit_feature(ids["plate"])
    policy = panel.groups_scroll.horizontalScrollBarPolicy
    assert panel._held_since and policy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    qtbot.waitUntil(lambda: not panel._held_since, timeout=20000)
    assert policy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded  # still a last resort (D2791)
    panel.reject()


def test_a_slow_preview_shows_that_it_works(qtbot: QtBot, window: MainWindow) -> None:
    """The old preview stayed for over a second with nothing to say a new one was coming."""
    _open(qtbot, window)
    assert window.preview is not None
    window.preview.working.emit(True)
    assert window.feedback.running("preview")
    qtbot.waitUntil(lambda: not window.progress.isHidden(), timeout=5000)
    window.preview.working.emit(False)
    assert not window.feedback.busy and window.progress.isHidden()


def test_escape_drops_the_selection(qtbot: QtBot, window: MainWindow) -> None:
    """Escape in the 3D view did nothing when no command was open (D2968)."""
    tab, _ids = _open(qtbot, window)
    cleared: list[bool] = []
    tab.viewport.clear_selection = lambda: cleared.append(True)
    window._escape()
    assert cleared == []
    tab.selection = [_hole_wall(tab)]
    window._escape()
    assert cleared == [True]


# Size labels of the clicked feature --------------------------------------------------------


def test_the_old_sizes_go_while_the_panel_is_open(qtbot: QtBot, window: MainWindow) -> None:
    """A double click on a feature left its old size beside the one being typed."""
    _tab, ids = _open(qtbot, window)
    assert window.tree is not None and window.panel is not None
    window.tree.select(ids["plate"])
    window.model_dims.clicked_in_tree()
    assert window.model_dims.items
    window.edit_feature(ids["plate"])
    assert window.panel.is_editing and not window.model_dims.items
    window.panel.reject()
    assert window.model_dims.items


def test_the_size_label_of_a_mid_plane_extrude_is_at_its_end(
    qtbot: QtBot, window: MainWindow
) -> None:
    tab, ids = _open(qtbot, window)
    plate = tab.session.document.feature(ids["plate"])
    before = _depth_label(tab, ids["plate"])
    plate.params["end_condition"] = "mid_plane"
    half = _depth_label(tab, ids["plate"])
    assert max(abs(a - b) for a, b in zip(before, half, strict=True)) == pytest.approx(5.0)


def _depth_label(tab: DocumentTab, fid: str) -> tuple[float, float, float]:
    labels = model_dimensions(tab.session, fid)
    return next(d.anchor for d in labels if d.param == "depth")


def test_plain_scales_of_a_sweep_have_no_label(qtbot: QtBot, window: MainWindow) -> None:
    """A new sweep showed 5.00 mm, 1, 1 and 0 in the view."""
    _open(qtbot, window)
    assert window.panel is not None
    window.commands.actions["feature.sweep"].trigger()
    form: Any = window.panel.form
    form.profile_type.setCurrentIndex(form.profile_type.findData("circular"))
    geometry = PreviewGeometry(None, anchor=(0.0, 0.0, 0.0))
    assert [label.param for label in feature_labels(window.panel, geometry)] == ["diameter"]
    form.fields["scale_end"].edit.setText("0.5")
    shown = [label.param for label in feature_labels(window.panel, geometry)]
    assert shown == ["diameter", "scale_end"]
    window.panel.reject()
    window.commands.actions["feature.loft"].trigger()  # a bare 4 beside every loft
    assert feature_labels(window.panel, geometry) == []
    window.panel.reject()


def test_plain_values_of_a_thread_have_no_label(qtbot: QtBot, window: MainWindow) -> None:
    """A new thread showed 0.00 deg twice, 0.00 mm and 1 over the shaft."""
    _open(qtbot, window)
    assert window.panel is not None
    window.commands.actions["feature.modeled_thread"].trigger()
    form: Any = window.panel.form
    geometry = PreviewGeometry(None, anchor=(0.0, 0.0, 0.0))
    shown = {label.param for label in feature_labels(window.panel, geometry)}
    assert shown == {"length", "diameter", "pitch"}
    form.fields["starts"].edit.setText("2")
    shown = {label.param for label in feature_labels(window.panel, geometry)}
    assert shown == {"length", "diameter", "pitch", "starts"}
    window.panel.reject()


@pytest.mark.parametrize("distance, into_the_part", [(10.0, True), (0.0, False), (5.0, False)])
def test_a_cut_from_a_plane_with_the_part_behind_it_goes_into_the_part(
    qtbot: QtBot, window: MainWindow, distance: float, into_the_part: bool
) -> None:
    """The plate is 10 mm thick, from its sketch plane up. A cut from a plane on its top
    went away from it and removed nothing (D3004)."""
    doc, _ext = plate()
    plane = doc.new_feature_id()
    params: dict[str, Any] = {"method": "offset", "distance": Param(str(distance), distance)}
    base = {"feature": "f2"}
    doc.features.append(Feature(plane, "ref_plane", "Plane 1", params=params, refs={"first": base}))
    circle = Sketch()
    circle.add_circle(25.0, 25.0, 5.0)
    sid = add_sketch(doc, circle, {"feature": plane})
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        tab = window.add_session(session)
    assert window.panel is not None
    FeatureFlow(window).open_panel(tab, sid, "extrude", "cut")
    assert window.panel.feature is not None
    assert window.panel.feature.params["reverse"] is into_the_part
    window.panel.reject()
    FeatureFlow(window).open_panel(tab, sid, "extrude", "boss")
    assert window.panel.feature is not None
    assert window.panel.feature.params["reverse"] is False  # a boss goes away from the part
    window.panel.reject()


def test_a_through_all_extrude_shows_no_depth_on_the_part(qtbot: QtBot, window: MainWindow) -> None:
    """The depth from before the end was changed stayed on the part as a label."""
    tab, ids = _open(qtbot, window)
    feature = tab.session.document.feature(ids["plate"])

    def shown() -> list[str]:
        labels = model_dimensions(tab.session, ids["plate"])
        return [d.param for d in labels if d.param is not None]

    assert shown() == ["depth"]
    feature.params["depth2"] = Param("3", 3.0)
    assert shown() == ["depth"]  # Direction 2 is off
    feature.params["end_condition2"] = "blind"
    assert shown() == ["depth", "depth2"]
    feature.params["end_condition"] = "through_all"
    assert shown() == ["depth2"]


def test_the_second_depth_is_on_the_other_side_also_when_reversed(
    qtbot: QtBot, window: MainWindow
) -> None:
    tab, ids = _open(qtbot, window)
    feature = tab.session.document.feature(ids["plate"])
    feature.params.update({"depth2": Param("3", 3.0), "end_condition2": "blind", "reverse": True})
    labels = {d.param: d.anchor for d in model_dimensions(tab.session, ids["plate"]) if d.param}
    apart = max(abs(a - b) for a, b in zip(labels["depth"], labels["depth2"], strict=True))
    depth = feature.params["depth"]
    assert isinstance(depth, Param)
    assert apart == pytest.approx(depth.value + 3.0)


def test_a_diameter_on_the_part_uses_a_letter_the_view_can_draw(
    qtbot: QtBot, window: MainWindow
) -> None:
    """The 3D view drew an empty box for the diameter sign."""
    doc, _ext = plate()
    circle = Sketch()
    eid = circle.add_circle(25.0, 25.0, 6.0)
    circle.dimension("diameter", [eid], Param("12", 12.0))
    sid = add_sketch(doc, circle, {"feature": "f2"})
    session = DocumentSession(doc, None, window)
    with qtbot.waitSignal(session.rebuilt, timeout=20000):
        window.add_session(session)
    assert [d.text for d in model_dimensions(session, sid)] == ["\u00d812.00"]
