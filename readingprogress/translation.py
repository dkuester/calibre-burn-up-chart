"""Qt-/Calibre-free loading of the plugin's translation.

``localization.py`` supplies Calibre's language and the plugin folder; the
lookup and loading live here so they are unit-testable. Since Calibre
always loads plugins from a ZIP, gettext cannot read the .mo file directly
from the archive – it is therefore extracted to a temporary directory.
This module must not import ``calibre`` or ``qt``.
"""

import gettext
import hashlib
import os
import zipfile


def language_codes(lang):
    """'de_DE' → ['de_DE', 'de']; 'de' → ['de']."""
    codes = [lang]
    if "_" in lang:
        codes.append(lang.split("_")[0])
    return codes


def cache_name(zip_path, code):
    """Name of the extracted .mo, unique per plugin ZIP and language."""
    short = hashlib.md5(zip_path.encode("utf-8")).hexdigest()[:8]
    return f"readingprogress_{code}_{short}.mo"


def mo_from_zip(zip_path, codes, tmpdir):
    """Extracts the first matching .mo of the ZIP to ``tmpdir`` and
    returns its path, or ``None``."""
    with zipfile.ZipFile(zip_path) as z:
        for code in codes:
            rel = f"translations/{code}/LC_MESSAGES/readingprogress.mo"
            try:
                data = z.read(rel)
            except KeyError:
                continue
            target = os.path.join(tmpdir, cache_name(zip_path, code))
            with open(target, "wb") as f:
                f.write(data)
            return target
    return None


def mo_from_folder(folder, codes):
    """Path of the first matching .mo in the plugin folder, or ``None``."""
    for code in codes:
        path = os.path.join(folder, "translations", code,
                            "LC_MESSAGES", "readingprogress.mo")
        if os.path.exists(path):
            return path
    return None


def find_mo(lang, plugin_dir, tmpdir):
    """The .mo for ``lang``, from the plugin ZIP or folder, or ``None``."""
    codes = language_codes(lang)
    if plugin_dir.endswith(".zip"):
        return mo_from_zip(plugin_dir, codes, tmpdir)
    return mo_from_folder(plugin_dir, codes)


def load_gettext(lang, plugin_dir, tmpdir, log=print):
    """The ``gettext`` function for ``lang``. Without a translation, or if
    loading fails (reported through ``log``), the text comes back as is."""
    try:
        mo_path = find_mo(lang, plugin_dir, tmpdir)
        if mo_path is None:
            return gettext.NullTranslations().gettext
        with open(mo_path, "rb") as f:
            return gettext.GNUTranslations(f).gettext
    except Exception as e:
        log(f"ReadingProgress: localization error: {e}")
        return gettext.NullTranslations().gettext
