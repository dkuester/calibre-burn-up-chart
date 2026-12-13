"""Tests for the translation tool (tools/update_translations.py) and the
checked-in German catalog."""

import gettext
import shutil

import pytest
import update_translations as ut

needs_xgettext = pytest.mark.skipif(
    shutil.which("xgettext") is None, reason="GNU gettext (xgettext) not installed"
)
needs_msgfmt = pytest.mark.skipif(
    shutil.which("msgfmt") is None, reason="GNU gettext (msgfmt) not installed"
)

PO = """\
msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

# Kept
msgid "Hello"
msgstr "Hallo"

# Gone, glued to the next entry
msgid "Old"
msgstr "Alt"
# Kept, too
msgid "Quote \\"x\\""
msgstr "Zitat \\"x\\""

msgid "Open"
msgstr ""

msgid "Gone"
msgstr "Weg"
"""


def _po(tmp_path, text=PO):
    p = tmp_path / "x.po"
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_po_reads_entries_and_unescapes(tmp_path):
    cat = ut.parse_po(_po(tmp_path))
    assert cat.pop("").startswith("Content-Type")
    assert cat == {
        "Hello": "Hallo",
        "Old": "Alt",
        'Quote "x"': 'Zitat "x"',
        "Open": "",
        "Gone": "Weg",
    }


def test_parse_po_joins_continuation_lines(tmp_path):
    p = _po(tmp_path, 'msgid "A"\n"B"\nmsgstr "C"\n"D"\n')
    assert ut.parse_po(p) == {"AB": "CD"}


def test_check_reports_untranslated_and_orphaned():
    cat = {"Hello": "Hallo", "Open": "", "Gone": "Weg"}
    untranslated, orphaned = ut.check(cat, {"Hello", "Open", "New"})
    assert untranslated == ["New", "Open"]
    assert orphaned == ["Gone"]


def test_check_never_calls_extra_ids_orphaned():
    extra = next(iter(ut.EXTRA_IDS))
    assert ut.check({extra: "x"}, set())[1] == []


def test_prune_removes_entry_with_comment_and_keeps_neighbours(tmp_path):
    p = _po(tmp_path)
    removed = ut.prune(p, {"Old", "Gone"})
    assert removed == ["Old", "Gone"]
    text = p.read_text(encoding="utf-8")
    assert "Gone" not in text and "Alt" not in text and "glued" not in text
    assert "# Kept, too\nmsgid" in text
    assert "# Kept\nmsgid" in text
    cat = ut.parse_po(p)
    cat.pop("")
    assert cat == {
        "Hello": "Hallo",
        'Quote "x"': 'Zitat "x"',
        "Open": "",
    }
    assert not text.endswith("\n\n")


def test_prune_without_orphans_leaves_file_alone(tmp_path):
    p = _po(tmp_path)
    assert ut.prune(p, set()) == []
    assert p.read_text(encoding="utf-8") == PO


@needs_xgettext
def test_extract_finds_underscore_and_tr_not_other_calls(tmp_path):
    (tmp_path / "m.py").write_text(
        'a = _("One")\nb = tr("Two \\u00e4")\nc = other("Three")\n'
        'd = _("Long "\n    "string")\n',
        encoding="utf-8",
    )
    assert ut.extract(tmp_path) == {"One", "Two ä", "Long string"}


@needs_msgfmt
def test_build_mo_matches_the_po(tmp_path):
    po = _po(tmp_path)
    mo = tmp_path / "x.mo"
    ut.build_mo(po, mo)
    cat = gettext.GNUTranslations(mo.open("rb"))._catalog
    assert cat["Hello"] == "Hallo"
    assert "Open" not in cat  # empty msgstr is not compiled


@pytest.fixture
def gettext_present(monkeypatch):
    """main() checks for xgettext; the tests below stub extract() anyway."""
    monkeypatch.setattr(ut.shutil, "which", lambda name: "/usr/bin/" + name)


def test_main_reports_problems_with_exit_status(
    tmp_path, capsys, monkeypatch, gettext_present
):
    po = _po(tmp_path)
    monkeypatch.setattr(ut, "extract", lambda src: {"Hello", "New"})
    code = ut.main(["--po", str(po), "--src", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "New" in out and "Gone" in out


def test_main_prune_and_build_fix_the_orphans(
    tmp_path, capsys, monkeypatch, gettext_present
):
    po = _po(tmp_path)
    monkeypatch.setattr(ut, "extract", lambda src: {"Hello", 'Quote "x"', "Open"})
    built = []
    monkeypatch.setattr(ut, "build_mo", lambda p, m: built.append((p, m)))
    code = ut.main(["--po", str(po), "--src", str(tmp_path), "--prune", "--build"])
    # "Open" has no translation yet, so the exit status stays 1
    assert code == 1
    assert "Old" not in ut.parse_po(po) and "Gone" not in ut.parse_po(po)
    assert built == [(po, po.with_suffix(".mo"))]


def test_main_clean_catalog_returns_zero(
    tmp_path, monkeypatch, capsys, gettext_present
):
    po = _po(tmp_path, 'msgid "A"\nmsgstr "B"\n')
    monkeypatch.setattr(ut, "extract", lambda src: {"A"})
    assert ut.main(["--po", str(po), "--src", str(tmp_path)]) == 0


def test_main_without_xgettext_fails_cleanly(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ut.shutil, "which", lambda name: None)
    assert ut.main(["--po", str(_po(tmp_path)), "--src", str(tmp_path)]) == 2
    assert "xgettext" in capsys.readouterr().err


# --- the checked-in catalog -------------------------------------------------


@needs_xgettext
def test_checked_in_po_is_complete_and_has_no_orphans():
    untranslated, orphaned = ut.check(ut.parse_po(ut.PO), ut.extract(ut.SRC))
    assert untranslated == []
    assert orphaned == []


def test_checked_in_mo_matches_the_po():
    po = {k: v for k, v in ut.parse_po(ut.PO).items() if k and v}
    with ut.MO.open("rb") as f:
        mo = {k: v for k, v in gettext.GNUTranslations(f)._catalog.items() if k}
    assert mo == po
