"""Shared helpers of the Qt tests (``test_qt_smoke.py``,
``test_qt_interaction.py``): a small fake library, the shims installation,
and drawing with error collection.

Importing this module needs PyQt6; the tests skip themselves without it.
"""

import importlib
import os
import sys
import types
from datetime import date, timedelta

import pytest

pytest.importorskip("PyQt6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import qt_shims  # noqa: E402
from config_setup import config_defaults  # noqa: E402

PREFIX = qt_shims.PREFIX
TODAY = date(2025, 10, 1)

# Errors raised while drawing. PyQt6 aborts the whole process when an
# exception escapes a Qt callback, so they are collected here (the
# plugin's own paint-error handler and sys.excepthook) and checked after
# each drawing instead.
ERRORS = []


class _Meta:
    """``field_metadata``: the custom columns and their types."""

    def __init__(self, types):
        self.types = types

    def custom_field_keys(self):
        return list(self.types)

    def __getitem__(self, key):
        return {"datatype": self.types[key]}


class _Backend:
    """``backend.execute``: the labels of the custom columns."""

    def __init__(self, labels=()):
        self.labels = list(labels)

    def execute(self, sql):
        return [(label,) for label in self.labels]


class FakeLibrary:
    """Enough of calibre's ``new_api`` for the data functions."""

    def __init__(self, books):
        self.books = books
        self.listeners = []
        self.created = []
        self.set_fields = []
        self.fail_set_field = False
        self.fail_create = False
        self.field_metadata = _Meta({
            "#gelesen": "bool", "#last_read": "datetime"})
        self.backend = _Backend()

    def all_book_ids(self):
        return sorted(self.books)

    def all_field_for(self, field, ids):
        return {b: self.books[b].get(field) for b in ids if b in self.books}

    def create_custom_column(self, label, name, datatype, is_multiple,
                             **kwargs):
        if self.fail_create:
            raise RuntimeError("cannot create " + label)
        self.created.append((label, name, datatype, is_multiple, kwargs))
        self.backend.labels.append(label)

    def set_field(self, column, mapping):
        if self.fail_set_field:
            raise RuntimeError("cannot set " + column)
        self.set_fields.append((column, dict(mapping)))
        for book_id, value in mapping.items():
            self.books[book_id][column] = value

    def add_listener(self, listener):
        self.listeners.append(listener)

    def remove_listener(self, listener):
        self.listeners.remove(listener)


def make_books():
    """A small library over three years: read, unread, series, tags."""
    books = {}
    start = date(2022, 1, 10)
    for i in range(1, 61):
        added = start + timedelta(days=i * 17)
        read = i % 3 != 0
        books[i] = {
            "title": f"Book {i}",
            "authors": (f"Author {i % 7}",),
            "timestamp": added,
            "#gelesen": read,
            "#last_read": (added + timedelta(days=20 + i * 3)
                           if read else None),
            "series": f"Series {i % 5}" if i % 4 else None,
            "series_index": float(i % 9 + 1),
            "tags": (f"Tag {i % 4}", f"Tag {i % 6}"),
            "pages": 150 + i * 7,
            "formats": ("EPUB",),
        }
    return books




class Env:
    """What the Qt tests get: config, message recorder, fake library and
    ``load`` for the plugin modules."""


def make_env():
    """Installs the shims; returns ``(env, undo)``."""
    config = qt_shims.FakeConfig()
    config.defaults.update(config_defaults())
    modules, recorder, config_dir = qt_shims.install(config)
    patch = pytest.MonkeyPatch()
    for name, module in modules.items():
        patch.setitem(sys.modules, name, module)
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    patch.setattr(sys, "excepthook",
                  lambda kind, error, trace: ERRORS.append(error))
    env = Env()
    env.config = config
    env.messages = recorder
    env.config_dir = config_dir
    env.app = app
    env.db = FakeLibrary(make_books())
    env.load = lambda name: load_module(name, patch)

    def reset():
        """Forget settings and recorded messages of earlier tests."""
        config.stored.clear()
        del recorder.calls[:]
        recorder.results.update(choose_save_file=None,
                                question_dialog=True)
        del ERRORS[:]
        qt_shims.Gui.current = None

    env.reset = reset

    def undo():
        qt_shims.forget_plugin_modules()
        patch.undo()

    return env, undo


def load_module(name, patch):
    """Imports a plugin module under the shims; its paint-error handler
    records the error, so a drawing failure fails the test instead of
    only being logged to a file."""
    module = importlib.import_module(f"{PREFIX}.{name}")
    if hasattr(module, "show_paint_error"):
        patch.setattr(module, "show_paint_error",
                      lambda widget, error: ERRORS.append(error))
    return module


def draw(widget, width=900, height=600):
    del ERRORS[:]
    widget.resize(width, height)
    widget.show()
    image = widget.grab()
    widget.close()
    assert ERRORS == []
    assert not image.isNull()
    return image


def make_gui(qt, library=None):
    """A stand-in for calibre's main window with a library, a status bar
    and a search box that record what the plugin does to them."""
    from PyQt6.QtWidgets import QWidget

    class StatusBar(QWidget):
        def __init__(self):
            super().__init__()
            self.widgets = []
            self.messages = []

        def addPermanentWidget(self, widget):
            self.widgets.append(widget)

        def show_message(self, text, ms=0):
            self.messages.append(text)

    class Search:
        def __init__(self):
            self.searches = []

        def set_search_string(self, text):
            self.searches.append(text)

    class Db:
        library_id = "test-library"

        def __init__(self, new_api):
            self.new_api = new_api

    class Gui(QWidget):
        pass

    gui = Gui()
    gui.current_db = Db(library or qt.db)
    gui.status_bar = StatusBar()
    gui.search = Search()
    gui.iactions = {}
    gui.refreshed = []
    model = types.SimpleNamespace(refresh_ids=gui.refreshed.append)
    gui.library_view = types.SimpleNamespace(model=lambda: model)
    return gui


def shims_gui(gui):
    """Makes ``gui`` what ``calibre.gui2.ui.get_gui()`` returns."""
    qt_shims.Gui.current = gui


def menu_entries(menu):
    """The texts of a menu's entries (separators left out)."""
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def trigger(menu, text):
    """Triggers the entry ``text`` of ``menu``."""
    for item in menu.actions():
        if item.text() == text:
            item.trigger()
            return
    raise AssertionError(f"no menu entry {text!r}")
