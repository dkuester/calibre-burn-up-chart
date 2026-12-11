"""Stand-ins for calibre's GUI modules, so the plugin's dialogs can be
imported and drawn with a plain PyQt6 (see ``test_qt_smoke.py``).

``qt.core`` is calibre's flat re-export of PyQt6; ``calibre.gui2`` and
``calibre.utils.localization`` are reduced to what the plugin imports; the
package ``calibre_plugins.readingprogress`` is the plugin folder with a
dict as its config (no ``__init__.py``, which needs calibre itself).
"""

import enum
import sys
import tempfile
import types
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent / "readingprogress"
PREFIX = "calibre_plugins.readingprogress"


def _module(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    return module


def _qt_core():
    from PyQt6 import QtCore, QtGui, QtWidgets
    qt_core = _module("qt.core")
    for source in (QtCore, QtGui, QtWidgets):
        for name in dir(source):
            if not name.startswith("__"):
                setattr(qt_core, name, getattr(source, name))
    return qt_core


class FakeConfig:
    """Like calibre's ``JSONConfig``: stored values fall back to the
    defaults; ``defaults`` is a dict the plugin fills."""

    def __init__(self):
        self.defaults = {}
        self.stored = {}

    def __getitem__(self, key):
        if key in self.stored:
            return self.stored[key]
        return self.defaults[key]

    def __setitem__(self, key, value):
        self.stored[key] = value

    def __delitem__(self, key):
        self.stored.pop(key, None)


class EventType(enum.Enum):
    """The few library events the plugin listens to."""

    metadata_changed = 1
    book_created = 2
    books_removed = 3
    format_added = 4


def _interface_action():
    """A stand-in for calibre's ``InterfaceAction`` base class."""
    from PyQt6.QtCore import QObject
    from PyQt6.QtGui import QAction

    class InterfaceAction(QObject):
        def __init__(self, gui):
            super().__init__(gui)
            self.gui = gui
            self.qaction = QAction("action", gui)
            self.settings_opened = []
            self.interface_action_base_plugin = types.SimpleNamespace(
                do_user_config=self.settings_opened.append)

    return InterfaceAction


class Recorder:
    """Records the calls of calibre's message-box helpers."""

    def __init__(self):
        self.calls = []
        self.results = {}

    def __call__(self, name, result=None):
        self.results.setdefault(name, result)

        def helper(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            return self.results[name]
        return helper


class Gui:
    """The main window ``get_gui()`` returns; tests set ``current``."""

    current = None


def install(config):
    """Returns ``({module name: module}, recorder, config_dir)``: the
    modules to put into ``sys.modules``, the :class:`Recorder` of the
    message boxes and the directory standing for calibre's config
    folder."""
    recorder = Recorder()
    config_dir = tempfile.mkdtemp(prefix="readingprogress-config-")
    gui2 = _module(
        "calibre.gui2",
        error_dialog=recorder("error_dialog"),
        warning_dialog=recorder("warning_dialog"),
        info_dialog=recorder("info_dialog"),
        question_dialog=recorder("question_dialog", True),
        choose_save_file=recorder("choose_save_file", None),
        __path__=[],
    )
    localization = _module("calibre.utils.localization",
                           get_lang=lambda: "en")
    package = _module(PREFIX, config=config, __version_str__="0",
                      __path__=[str(PLUGIN_DIR)])
    modules = {
        "qt": _module("qt", __path__=[]),
        "qt.core": _qt_core(),
        "calibre": _module("calibre", __path__=[]),
        "calibre.gui2": gui2,
        "calibre.gui2.ui": _module("calibre.gui2.ui",
                                   get_gui=lambda: Gui.current),
        "calibre.gui2.actions": _module(
            "calibre.gui2.actions", InterfaceAction=_interface_action()),
        "calibre.utils.config": _module(
            "calibre.utils.config", JSONConfig=lambda name: FakeConfig(),
            config_dir=config_dir),
        "calibre.db": _module("calibre.db", __path__=[]),
        "calibre.db.listeners": _module("calibre.db.listeners",
                                        EventType=EventType),
        "calibre.utils": _module("calibre.utils", __path__=[]),
        "calibre.utils.localization": localization,
        "calibre_plugins": _module("calibre_plugins", __path__=[]),
        PREFIX: package,
    }
    return modules, recorder, config_dir


def forget_plugin_modules():
    """Drops the plugin modules imported under the shims."""
    for name in [n for n in sys.modules if n.startswith(PREFIX + ".")]:
        del sys.modules[name]
