"""Visible names for values that used to share a dimension icon (D2890)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from fdcad.samples.make import SAMPLE_DIR
from fdcad.ui import accessibility, strings
from fdcad.ui.layout_items import widget_at
from fdcad.ui.main_window.new_feature import phase2_feature
from fdcad.ui.main_window.window import MainWindow
from tests.ui.sweep_support import open_part, pump
from tests.ui.test_panel_widths import _folders, _too_wide, window  # noqa: F401


@pytest.mark.parametrize(
    ("sample", "kind", "names"),
    [
        (
            "enclosure",
            "extrude",
            {
                "depth": "Depth",
                "end_scale": "End scale",
                "profile_offset": "Offset",
                "depth2": "Depth 2",
            },
        ),
        (
            "twisted_sweep",
            "sweep",
            {
                "scale_start": "Start scale",
                "scale_end": "End scale",
                "show_section": "Show section",
            },
        ),
        ("lofted_handle", "loft", {"show_section": "Show section"}),
    ],
)
def test_named_values(window: MainWindow, sample: str, kind: str, names: dict[str, str]) -> None:  # noqa: F811
    tab = open_part(window, SAMPLE_DIR / f"{sample}.fdprt")
    feature = next(f for f in tab.session.document.features if f.type == kind)
    panel = window.panel
    assert panel is not None
    default = window.default_left_width()
    try:
        for large in (False, True):
            accessibility.apply_large_controls(window, large)
            window.edit_feature(feature.id)
            pump(30)
            assert not _too_wide(window, default)
            fields = panel.form.fields if panel.form else panel.values
            if kind == "sweep":
                first = fields["scale_start"].edit
                first.setFocus()
                QTest.keyClick(first, Qt.Key.Key_Tab)
                assert fields["scale_end"].edit.hasFocus()
            starts = {panel.sketch_box.mapTo(panel, QPoint()).x()} if kind == "extrude" else set()
            for key, name in names.items():
                field = fields[key]
                row = field.parentWidget()
                lead = widget_at(row.layout(), 0)
                assert isinstance(lead, QLabel) and lead.text() == name
                assert lead.isVisible() and lead.buddy() is field.edit
                assert row.findChild(QLabel, "field_icon") is None
                assert lead.toolTip() and lead.toolTip() in field.edit.toolTip()
                assert lead.width() >= max(
                    lead.fontMetrics().horizontalAdvance(w) for w in name.split()
                )
                assert lead.height() >= lead.heightForWidth(lead.width())
                starts.add(field.mapTo(panel, QPoint()).x())
                if field.x() > lead.x():
                    if " " not in name:
                        middle = field.edit.mapTo(row, field.edit.rect().center()).y()
                        assert abs(lead.geometry().center().y() - middle) <= 1
                else:
                    assert lead.geometry().bottom() < field.y() and field.x() == lead.x()
                text = "2in + 1mm" if key in ("depth", "depth2", "profile_offset") else "1 + 2"
                field.edit.setText(text)
                param = field.param()
                assert param is not None and param.expr == text
                assert field.info.text().startswith("= ")
            pump(20)
            assert len(starts) == 1
            assert not _too_wide(window, default)
            assert panel.groups_scroll.horizontalScrollBar().maximum() == 0
            panel.cancel()
            pump(20)
    finally:
        accessibility.apply_large_controls(window, False)


@pytest.mark.parametrize("ftype", sorted(strings.VALUE_NAMES))
def test_a_tool_with_several_values_names_each(window: MainWindow, ftype: str) -> None:  # noqa: F811
    """Split for Printing showed four values with one icon and no names (D3095)."""
    tab = open_part(window, SAMPLE_DIR / "split_with_pins.fdprt")
    panel = window.panel
    assert panel is not None
    default = window.default_left_width()
    doc = tab.session.document
    try:
        for large in (False, True):
            accessibility.apply_large_controls(window, large)
            panel.begin(tab.session, phase2_feature(doc, ftype, "boss"), is_new=True)
            assert panel.form is not None
            pump(30)
            assert not _too_wide(window, default)
            for name, shown in strings.VALUE_NAMES[ftype].items():
                lead = widget_at(panel.form.fields[name].parentWidget().layout(), 0)
                assert isinstance(lead, QLabel) and lead.text() == shown
                assert lead.buddy() is panel.form.fields[name].edit
            panel.reject()
    finally:
        accessibility.apply_large_controls(window, False)
