"""Stand-ins for calibre's GUI modules, so the plugin's dialogs can be
imported and drawn with a plain PyQt6 (see ``test_qt_smoke.py``).

``qt.core`` is calibre's flat re-export of PyQt6; ``calibre.gui2`` and
``calibre.utils.localization`` are reduced to what the plugin imports; the
package ``calibre_plugins.readingprogress`` is the plugin folder with a
dict as its config (no ``__init__.py``, which needs calibre itself).
"""

import sys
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


class Recorder:
    """Records the calls of calibre's message-box helpers."""

    def __init__(self):
        self.calls = []

    def __call__(self, name, result=None):
        def helper(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            return result
        return helper


def install(config):
    """Returns ``{module name: module}`` to put into ``sys.modules`` and
    the :class:`Recorder` of the message boxes."""
    recorder = Recorder()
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
        "calibre.gui2.ui": _module("calibre.gui2.ui", get_gui=lambda: None),
        "calibre.utils": _module("calibre.utils", __path__=[]),
        "calibre.utils.localization": localization,
        "calibre_plugins": _module("calibre_plugins", __path__=[]),
        PREFIX: package,
    }
    return modules, recorder


def forget_plugin_modules():
    """Drops the plugin modules imported under the shims."""
    for name in [n for n in sys.modules if n.startswith(PREFIX + ".")]:
        del sys.modules[name]
