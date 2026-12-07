"""Locating and loading the .mo translation (translation.py)."""

import shutil
import zipfile
from pathlib import Path

import pytest
from translation import (
    cache_name,
    find_mo,
    language_codes,
    load_gettext,
    mo_from_folder,
    mo_from_zip,
)

_PLUGIN = Path(__file__).resolve().parent.parent / "readingprogress"
_REL = Path("translations/de/LC_MESSAGES/readingprogress.mo")
_REAL_MO = _PLUGIN / _REL


@pytest.fixture
def folder(tmp_path):
    target = tmp_path / "plugin" / _REL
    target.parent.mkdir(parents=True)
    shutil.copy(_REAL_MO, target)
    return tmp_path / "plugin"


@pytest.fixture
def zip_path(tmp_path):
    path = tmp_path / "ReadingProgress.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.write(_REAL_MO, str(_REL))
    return str(path)


def test_language_codes():
    assert language_codes("de_DE") == ["de_DE", "de"]
    assert language_codes("de") == ["de"]


def test_cache_name_depends_on_path_and_code():
    a = cache_name("/a/x.zip", "de")
    assert a == cache_name("/a/x.zip", "de")
    assert a != cache_name("/b/x.zip", "de")
    assert a != cache_name("/a/x.zip", "fr")
    assert a.startswith("readingprogress_de_")
    assert a.endswith(".mo")


def test_mo_from_folder_prefers_the_first_code(folder):
    assert mo_from_folder(str(folder), ["de"]) == str(folder / _REL)
    assert mo_from_folder(str(folder), ["de_DE", "de"]) == str(folder / _REL)


def test_mo_from_folder_missing(folder):
    assert mo_from_folder(str(folder), ["fr", "fr_FR"]) is None


def test_mo_from_zip_extracts_to_the_cache(zip_path, tmp_path):
    out = tmp_path / "cache"
    out.mkdir()
    path = mo_from_zip(zip_path, ["de_DE", "de"], str(out))
    assert Path(path).parent == out
    assert Path(path).name == cache_name(zip_path, "de")
    assert Path(path).read_bytes() == _REAL_MO.read_bytes()


def test_mo_from_zip_missing(zip_path, tmp_path):
    assert mo_from_zip(zip_path, ["fr"], str(tmp_path)) is None


def test_find_mo_in_a_folder(folder, tmp_path):
    assert find_mo("de", str(folder), str(tmp_path)) == str(folder / _REL)


def test_find_mo_in_a_zip(zip_path, tmp_path):
    path = find_mo("de", zip_path, str(tmp_path))
    assert Path(path).read_bytes() == _REAL_MO.read_bytes()


def test_load_gettext_translates(folder, tmp_path):
    tr = load_gettext("de", str(folder), str(tmp_path))
    assert tr("Target date") == "Zieldatum"


def test_load_gettext_from_zip(zip_path, tmp_path):
    tr = load_gettext("de_DE", zip_path, str(tmp_path))
    assert tr("Target date") == "Zieldatum"


def test_unknown_language_returns_the_text_unchanged(folder, tmp_path):
    tr = load_gettext("fr", str(folder), str(tmp_path))
    assert tr("Target date") == "Target date"


def test_broken_mo_falls_back_and_logs(folder, tmp_path):
    (folder / _REL).write_bytes(b"not a catalog")
    messages = []
    tr = load_gettext("de", str(folder), str(tmp_path), log=messages.append)
    assert tr("Target date") == "Target date"
    assert len(messages) == 1
    assert "localization error" in messages[0]


def test_unusable_language_falls_back_and_prints(folder, tmp_path, capsys):
    tr = load_gettext(None, str(folder), str(tmp_path))
    assert tr("Target date") == "Target date"
    assert "localization error" in capsys.readouterr().out
