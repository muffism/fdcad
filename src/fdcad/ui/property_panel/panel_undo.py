"""Undo and Redo inside an open feature panel (D3040).

The part's own undo stack is off while a panel is open: a step taken back there would
change the part under the panel. So the panel has a stack of its own. Every change of a
value, a choice or a pick is one step, and Undo shows the panel as it was before it. The
part does not change: OK is still one step of the part. The steps go when the panel
closes.
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QUndoCommand, QUndoStack
from PySide6.QtWidgets import QApplication, QLineEdit, QWidget

from fdcad.core.document.model import Feature, Param
from fdcad.ui import strings

if TYPE_CHECKING:
    from PySide6.QtGui import QAction

    from fdcad.ui.property_panel.panel import PropertyPanel


def _changed_values(before: Feature, after: Feature) -> dict[tuple[str, str], tuple[Any, Any]]:
    """What differs between two states: (group, name) to the value before and after."""
    out = {}
    for group in ("params", "refs", "data"):
        old, new = getattr(before, group), getattr(after, group)
        for name in {*old, *new}:
            if old.get(name) != new.get(name):
                out[(group, name)] = (old.get(name), new.get(name))
    return out


class _Step(QUndoCommand):
    """One change in the panel: the feature before it and after it."""

    def __init__(self, history: PanelHistory, before: Feature, after: Feature) -> None:
        super().__init__(strings.PANEL_CHANGE.format(name=after.name))
        self.history = history
        self.before, self.after = before, after
        #: True while the panel holds something that cannot be read, such as half a
        #: number. There is nothing to redo then.
        self.unread = False
        self.field: QWidget | None = None  # the text field it was typed in
        self.held = False  # made while a mouse button was down: a drag
        self._shown = True  # the change is on screen when the step is made

    def redo(self) -> None:
        """Show the feature after the change."""
        if not self._shown:
            self.history.show(self.after)
        self._shown = True

    def undo(self) -> None:
        """Show the feature as it was before the change."""
        self._shown = False
        self.setObsolete(self.unread or self.before == self.after)
        self.history.show(self.before)


class PanelHistory(QObject):
    """The undo stack of the property panel, from opening a feature to OK or Cancel."""

    #: Undo or Redo was pressed and the panel has no step for it: what to do instead.
    nothing_left = Signal(str)

    def __init__(self, panel: PropertyPanel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.stack = QUndoStack(self)
        #: The window's Undo and Redo. Their keys work in the panel's fields too.
        self.undo_action: QAction | None = None
        self.redo_action: QAction | None = None
        self._now: Feature | None = None  # the panel's last answer: None when not complete
        self._state: Feature | None = None  # what the panel shows
        self._whole = True  # whether that is all the feature needs
        self._adopt = False  # the next state is one that was shown on purpose: no step
        self._dropping = False
        self._open = False  # the next change may belong to the last step
        self._following = False
        self._watched: QWidget | None = None
        #: All the changes of one turn of the event loop are one step.
        self._soon = QTimer(self)
        self._soon.setSingleShot(True)
        self._soon.setInterval(0)
        self._soon.timeout.connect(self.note)

    # Following the panel ------------------------------------------------------------

    def start(self) -> None:
        """A feature opened. Its first settled state is where Undo ends."""
        now = self._now
        self.stop()
        self._now = now
        app: Any = QApplication.instance()
        app.focusChanged.connect(self._focus_moved)
        self._following = True
        self._focus_moved(None, QApplication.focusWidget())
        self._soon.start()

    def stop(self) -> None:
        """The panel closed: drop every step."""
        self._soon.stop()
        if self._following:
            app: Any = QApplication.instance()
            app.focusChanged.disconnect(self._focus_moved)
            self._following = False
        self._watch(None)
        self._now = self._state = None
        self._adopt = False
        self.stack.clear()

    def changed(self, feature: Feature | None) -> None:
        """The panel changed to ``feature`` (None: not complete): note it when this turn of
        the event loop is over. The panel is not asked again then: that would clear the
        message a preview has put there meanwhile."""
        self._now = copy.deepcopy(feature)
        if self._following:
            self._soon.start()

    def show(self, feature: Feature) -> None:
        """Undo and Redo: put ``feature`` into the panel."""
        if self._dropping:
            return
        self._state, self._adopt, self._open = feature, True, False
        self.panel.put_back(feature)
        self._soon.start()

    def note(self) -> None:
        """Make a step of what changed since the last one, or add it to that step."""
        self._soon.stop()
        if self.panel.feature is None:
            return
        old, was_whole = self._state, self._whole
        state, whole = self._read(old)
        self._state, self._whole = state, whole
        if old is None or self._adopt:
            self._adopt = False
            return
        if state == old and whole == was_whole:
            return
        unread = not whole and state == old
        field = QApplication.focusWidget()
        field = field if isinstance(field, QLineEdit) else None
        held = bool(QApplication.mouseButtons() & Qt.MouseButton.LeftButton)
        step = self._last()
        if step is not None and self._belongs(step, state, field, held):
            step.after, step.unread = state, unread
            if state == step.before and not unread:  # back where it began: no step
                self._dropping = True
                self.stack.undo()
                self._dropping = False
            return
        step = _Step(self, old, state)
        step.unread, step.field, step.held = unread, field, held
        self.stack.push(step)
        self._open = True

    def end_step(self) -> None:
        """The next change is a step of its own (a drag ended)."""
        if self._soon.isActive():
            self.note()
        self._open = False

    def _last(self) -> _Step | None:
        index = self.stack.index()
        if index == 0 or index != self.stack.count():
            return None
        step = self.stack.command(index - 1)
        return step if isinstance(step, _Step) else None

    def _belongs(self, step: _Step, state: Feature, field: QWidget | None, held: bool) -> bool:
        """True when a change goes on from ``step``: what is typed in one visit to a
        field, one drag, and all changes until the panel can be read again."""
        if step.unread:
            return True
        if not self._open:
            return False
        if held and step.held:
            return True
        was = _changed_values(step.before, step.after)
        now = _changed_values(step.after, state)
        if was.keys() != now.keys() or any(group == "refs" for group, _name in now):
            return False  # each pick is a step
        values = [v for pair in (*was.values(), *now.values()) for v in pair]
        if any(isinstance(v, bool) for v in values):
            return False  # each click on a tick box or a button is a step
        if field is not None and field is step.field:
            return True
        return len(now) == 1 and all(isinstance(v, Param) for v in values)

    def _read(self, old: Feature | None) -> tuple[Feature, bool]:
        """The feature as the panel shows it, and whether that is all it needs."""
        if self._now is not None:
            return self._now, True
        assert self.panel.feature is not None
        start = old if old is not None else self.panel.feature
        return self.panel.filled_so_far(start), False

    # Keys ---------------------------------------------------------------------------

    def _focus_moved(self, _old: QWidget | None, now: QWidget | None) -> None:
        self._open = False
        self._watch(now if now is not None and now.window() is self.panel.window() else None)

    def _watch(self, widget: QWidget | None) -> None:
        """See the keys of the widget that has the focus, and of no other."""
        import shiboken6

        if self._watched is not None and shiboken6.isValid(self._watched):
            self._watched.removeEventFilter(self)
        self._watched = widget
        if widget is not None:
            widget.installEventFilter(self)

    @staticmethod
    def _is_key(event: QKeyEvent, action: QAction | None) -> bool:
        return action is not None and QKeySequence(event.keyCombination()) in action.shortcuts()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Undo and Redo work on the panel also from its text fields, which would keep the
        keys. With no step left, say what to do."""
        kind = event.type()
        if kind not in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            return False
        if not isinstance(event, QKeyEvent):
            return False
        redo = self._is_key(event, self.redo_action)
        if not redo and not self._is_key(event, self.undo_action):
            return False
        typing = isinstance(watched, QLineEdit)
        if typing and not self.panel.isAncestorOf(watched):  # type: ignore[arg-type]
            return False  # another text box takes back its own text
        if kind is QEvent.Type.ShortcutOverride:
            if self._soon.isActive():
                self.note()  # what was typed just now
            if typing:
                event.ignore()
            return typing
        self.nothing_left.emit(strings.PANEL_NO_REDO if redo else strings.PANEL_NO_UNDO)
        return True
