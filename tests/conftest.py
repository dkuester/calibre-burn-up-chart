"""Shared fixtures and the import path for the tests.

``export_reading_status.py`` has no Calibre dependencies and is imported
here as a flat module. ``readingprogress/__init__.py`` must not be loaded
as a package because it imports ``calibre.customize`` – so
``readingprogress/`` is placed on ``sys.path`` as a directory (not a
package).
"""

import sys
from pathlib import Path

import pytest

_PLUGIN_DIR = Path(__file__).resolve().parent.parent / "readingprogress"
if str(_PLUGIN_DIR) not in sys.path:
    sys.path.insert(0, str(_PLUGIN_DIR))

# The development tools (not part of the plugin) are tested too
_TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))


class FakeDbApi:
    """Stand-in for Calibre's ``new_api`` – only the two used methods."""

    def __init__(self, books):
        # books: {book_id: {field: value}}
        self.books = books

    def all_book_ids(self):
        return sorted(self.books)

    def all_field_for(self, field, ids):
        return {bid: self.books[bid].get(field)
                for bid in ids if bid in self.books}


@pytest.fixture
def make_db():
    """Factory: ``make_db({book_id: {field: value}})`` returns a FakeDbApi."""
    return FakeDbApi


@pytest.fixture(scope="module")
def qt():
    """The plugin's dialogs under PyQt6 with calibre's GUI modules stubbed
    (see ``qt_shims.py``); skips without PyQt6."""
    pytest.importorskip("PyQt6")
    import qt_support
    env, undo = qt_support.make_env()
    yield env
    undo()


@pytest.fixture
def act(qt, monkeypatch):
    """``(action, gui, shown)``: the genesis-ed toolbar action, its stand-in
    main window (a fresh library) and the list of dialogs it ran
    (``QDialog.exec`` returns at once); skips without PyQt6."""
    pytest.importorskip("PyQt6")
    import qt_support
    from PyQt6.QtWidgets import QDialog
    qt.reset()
    main = qt.load("main")
    gui = qt_support.make_gui(
        qt, qt_support.FakeLibrary(qt_support.make_books()))
    qt_support.shims_gui(gui)
    shown = []

    def fake_exec(dialog):
        shown.append(dialog)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", fake_exec)
    action = main.ReadingProgressAction(gui)
    action.genesis()
    gui.iactions["Reading Progress"] = action
    action.initialization_complete()
    action.env = qt
    return action, gui, shown
