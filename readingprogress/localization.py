"""
gettext setup for the plugin.

Loads the translation for the language Calibre selected. The lookup and
loading are in ``translation.py`` (Qt-free, tested); this module only
supplies Calibre's language and the plugin folder.
"""

import os
import tempfile

from calibre.utils.localization import get_lang
from calibre_plugins.readingprogress.translation import load_gettext

_ = load_gettext(get_lang(), os.path.dirname(os.path.abspath(__file__)),
                 tempfile.gettempdir())
