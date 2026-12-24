"""The view zooms out when the preview of a depth grows out of it (D3001)."""

from collections.abc import Iterator
from typing import Any

import pytest
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from fdcad.core.document.model import Param
from fdcad.core.features.preview import PreviewGeometry
from fdcad.ui.viewport.preview import PreviewData, make_preview
from tests.core.features.test_features import plate
from tests.ui.test_view_proposals import view as kernel_view  # noqa: F401


@pytest.fixture
def view(kernel_view: Any, qapp: QApplication) -> Iterator[Any]:  # noqa: F811
    """A view that looks straight down on 20 by 20 mm, with a part of 10 by 10."""
    v = kernel_view
    v.show_part(BRepPrimAPI_MakeBox(10.0, 10.0, 1.0).Shape(), None)
    camera = v._view.Camera()
    camera.SetEyeAndCenter(gp_Pnt(5, 5, 100), gp_Pnt(5, 5, 0))
    camera.SetAspect(1.0)
    camera.SetScale(20.0)
    v._fitted = True
    yield v


def grown(length: float, follow: bool = True) -> PreviewData:
    box = BRepPrimAPI_MakeBox(length, 10.0, 1.0).Shape()
    return PreviewData(PreviewGeometry(box), follow=follow)


def scale(view: Any) -> float:
    return float(view._view.Camera().Scale())


def show(view: Any, length: float, follow: bool = True) -> None:
    view.show_preview(grown(length, follow), "depth", lambda _n, v: f"{v}")


def shows(view: Any, length: float) -> bool:
    """True when a preview of this length is all in the view."""
    from fdcad.ui.viewport.follow import _box

    return not view.box_outside_view(_box([BRepPrimAPI_MakeBox(length, 10.0, 1.0).Shape()]))


def test_a_preview_that_grows_out_of_the_view_is_brought_back(view: Any) -> None:
    show(view, 8.0)
    assert scale(view) == pytest.approx(20.0)
    show(view, 80.0)
    assert scale(view) > 25.0 and shows(view, 80.0)
    wide = scale(view)
    show(view, 9.0)  # smaller again: the view rests
    assert scale(view) == pytest.approx(wide)
    show(view, 400.0)
    assert scale(view) > wide and shows(view, 400.0)


def test_the_user_gets_their_view_back_when_the_panel_closes(view: Any) -> None:
    show(view, 8.0)
    show(view, 80.0)
    wide = scale(view)
    view.preview_closed(accepted=True)  # what was made needs the room
    assert scale(view) == pytest.approx(wide)
    view._view.Camera().SetScale(20.0)
    show(view, 8.0)
    show(view, 800.0)  # one digit too many
    show(view, 9.0)
    view.preview_closed(accepted=True)
    assert scale(view) == pytest.approx(20.0)
    show(view, 80.0)
    view.preview_closed(accepted=False)
    assert scale(view) == pytest.approx(20.0)
    show(view, 80.0)
    view._view.Camera().SetScale(30.0)  # moved by the user since: it stays
    view.preview_closed(accepted=False)
    assert scale(view) == pytest.approx(30.0)


def test_a_view_that_the_user_zoomed_stays(view: Any) -> None:
    show(view, 8.0)
    view._view.Camera().SetScale(5.0)  # looks at a detail
    show(view, 80.0)
    assert scale(view) == pytest.approx(5.0)


def test_a_preview_through_the_whole_part_is_not_followed(view: Any) -> None:
    show(view, 80.0, follow=False)
    assert scale(view) == pytest.approx(20.0)
    doc, ext = plate()
    feature = doc.feature(ext)
    feature.params["depth"] = Param("300", 300.0)
    assert make_preview(doc, feature, _results(doc)).follow
    feature.params["end_condition"] = "mid_plane"
    feature.params["end_condition2"] = "through_all"
    assert not make_preview(doc, feature, _results(doc)).follow


def test_the_view_rests_during_a_drag_and_follows_after_it(view: Any) -> None:
    show(view, 8.0)
    # The arrow is held: distances are read from the screen.
    view._drag_state = type("Held", (), {"handle": type("H", (), {"param": "x"})()})()
    show(view, 80.0)
    assert scale(view) == pytest.approx(20.0)
    view.finish_click_handle()
    assert shows(view, 80.0)


def test_the_zoom_out_runs_smoothly_and_typing_on_does_not_stop_it(view: Any, qtbot: QtBot) -> None:
    view.turn_ms = 80
    show(view, 8.0)
    show(view, 40.0)
    assert view._turn is not None and scale(view) == pytest.approx(20.0)
    show(view, 300.0)  # the next digit, before the first zoom out has ended
    qtbot.waitUntil(lambda: view._turn is None, timeout=5000)
    assert shows(view, 300.0)


def _results(doc: Any) -> Any:
    from fdcad.core.rebuild.runner import rebuild

    return dict(rebuild(doc))
