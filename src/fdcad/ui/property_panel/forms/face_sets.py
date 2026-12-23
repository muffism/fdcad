"""Face set pick lists for the face fillet, full round fillet and face to face chamfer
(DECISIONS D518, D520 and D2940).

Each set is a pick list with a title. A "Pick into" list chooses which set takes
the faces clicked in the view, until the user chooses another: in that list, with a
click in the other set, or with a right click in the view. A face is in one set only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEvent, QObject, Signal
from PySide6.QtWidgets import QComboBox, QLabel, QListView, QVBoxLayout, QWidget

from fdcad.ui import strings
from fdcad.ui.property_panel.forms.base import PickList, same_pick
from fdcad.ui.property_panel.groups import with_icon

if TYPE_CHECKING:
    from fdcad.core.document.model import Feature
    from fdcad.core.naming.names import NamedShape
    from fdcad.ui.property_panel.forms.base import FeatureForm


class FaceSets(QWidget):
    """Named face pick lists, keyed by their ``refs`` key, with a target chooser."""

    changed = Signal()

    def __init__(self, form_: FeatureForm, sets: list[tuple[str, str]], tooltip: str) -> None:
        super().__init__()
        self.form = form_
        self.target = QComboBox()
        self.target.setToolTip(strings.PANEL_TIPS["face_set_target"])
        self.lists: dict[str, PickList] = {}
        self.labels: dict[str, QLabel] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(with_icon("view.shaded", self.target.toolTip(), self.target))
        stored = form_.feature.refs
        for key, title in sets:
            label = QLabel(title)
            picks = PickList(form_.doc, tooltip)
            refs = stored.get(key, [])
            picks.set_refs(refs if isinstance(refs, list) else [])
            picks.changed.connect(self.changed.emit)
            picks.list.viewport().installEventFilter(self)
            layout.addWidget(label)
            layout.addWidget(picks)
            self.lists[key] = picks
            self.labels[key] = label
            self.target.addItem(title, key)
        #: Says that a clicked face is in another set already (D2940).
        self.note = QLabel()
        self.note.setObjectName("field_info")
        self.note.setWordWrap(True)
        self.note.hide()
        layout.addWidget(self.note)
        self.target.currentIndexChanged.connect(lambda _i: self._say(""))
        first_empty = next((k for k, p in self.lists.items() if not p.refs()), None)
        self.set_target(first_empty or sets[0][0])

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """A click in a list, also an empty one, sends the next picks to it."""
        if event.type() == QEvent.Type.MouseButtonPress:
            for key, picks in self.lists.items():
                if watched is picks.list.viewport():
                    self.set_target(key)
        return super().eventFilter(watched, event)

    def set_target(self, key: str) -> None:
        """Send the next picks to set ``key``."""
        self.target.setCurrentIndex(max(self.target.findData(key), 0))

    def show_set(self, key: str, shown: bool) -> None:
        """Show or hide one set (the centre set is for the full round only)."""
        self.labels[key].setVisible(shown)
        self.lists[key].setVisible(shown)
        view = self.target.view()
        if isinstance(view, QListView):
            view.setRowHidden(self.target.findData(key), not shown)
        if not shown and self.target.currentData() == key:
            self.set_target(self.shown_keys()[0])

    def shown_keys(self) -> list[str]:
        """Keys of the visible sets, in order."""
        return [k for k in self.lists if not self.lists[k].isHidden()]

    def take(self, body: NamedShape, shapes: list[Any]) -> str | None:
        """Picked faces go to the chosen set, which stays chosen. A face of another set
        is left where it is, and the note says so (D2940)."""
        from fdcad.ui.property_panel.forms.shell_form import face_refs

        refs, problem = face_refs(self.form, body, shapes)
        key = str(self.target.currentData())
        taken = ""
        for ref in refs:
            other = self._other_set(key, ref)
            if other is None:
                self.lists[key].add(ref)
            else:
                taken = strings.FACE_IN_OTHER_SET.format(set=self.labels[other].text())
        self._say(taken)
        return problem or taken or None

    def _other_set(self, key: str, ref: dict[str, Any]) -> str | None:
        """The shown set other than ``key`` that holds the face ``ref``, or None."""
        for other in self.shown_keys():
            if other != key and any(same_pick(ref, r) for r in self.lists[other].refs()):
                return other
        return None

    def _say(self, text: str) -> None:
        self.note.setText(text)
        self.note.setVisible(bool(text))

    def next_pick(self) -> str | None:
        """Right click in the view (TR207, D831): send the next picks to the next set.
        Returns its title, or None when the last set is chosen."""
        keys = self.shown_keys()
        index = keys.index(str(self.target.currentData())) + 1
        if index >= len(keys):
            return None
        self.set_target(keys[index])
        return self.labels[keys[index]].text()

    def write(self, feature: Feature, keys: list[str]) -> bool:
        """Write the sets in ``keys`` into ``feature.refs``. False when one is empty."""
        complete = True
        for key, picks in self.lists.items():
            feature.refs.pop(key, None)
            if key not in keys:
                continue
            refs = picks.refs()
            if refs:
                feature.refs[key] = refs
            else:
                complete = False
        return complete

    def mark_lost(self, names: list[str]) -> None:
        """Show lost faces first in each set."""
        for picks in self.lists.values():
            picks.mark_lost(names)
