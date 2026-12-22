"""Test setup: force the Qt offscreen platform so tests never need a GPU.

Tests marked ``slow`` (the long naming stress runs) are skipped unless pytest is
given ``--run-slow`` or the environment sets ``FDCAD_RUN_SLOW=1`` (D431).
"""

import os
import tempfile
from typing import Any

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Build notes, autosaves and logs of a test run never go to the user's own FDCAD folder.
_DATA = tempfile.TemporaryDirectory(prefix="fdcad-tests-", ignore_cleanup_errors=True)
os.environ.setdefault("FDCAD_DATA_DIR", _DATA.name)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--run-slow", action="store_true", help="also run tests marked slow")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--run-slow") or os.environ.get("FDCAD_RUN_SLOW") == "1":
        return
    skip = pytest.mark.skip(reason="slow: run with --run-slow or FDCAD_RUN_SLOW=1")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def qapp(qapp: Any) -> Any:
    """The QApplication of the tests, with garbage collected on the UI thread only (D639).

    The app does so from its first main window. A test of a panel or a session without
    one ran before that, and Python could then delete Qt objects in a rebuild thread,
    which ends the run with an access violation."""
    from fdcad.ui import gc_guard

    gc_guard.install()
    return qapp


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session) -> None:
    """Take down what the tests left the way the app does when it closes (D2982).

    A test may drop a window without closing it. PySide would delete those at exit in
    the order of their addresses, which could end a run that passed with a crash. An
    error while they go, or a window that stays, fails the run."""
    import sys
    import traceback

    widgets = sys.modules.get("PySide6.QtWidgets")
    app = widgets.QApplication.instance() if widgets is not None else None
    if app is None:
        return
    from fdcad.ui.shut_down import shut_down

    problems: list[str] = []
    before = sys.excepthook
    sys.excepthook = lambda *error: problems.append("".join(traceback.format_exception(*error)))
    try:
        left = shut_down(app)
    finally:
        sys.excepthook = before
    if left:
        problems.append(f"{left} windows are still there")
    if problems:
        print("\nWhile the windows the tests left were deleted:\n" + "\n".join(problems))
        if session.exitstatus == pytest.ExitCode.OK:
            session.exitstatus = pytest.ExitCode.TESTS_FAILED
