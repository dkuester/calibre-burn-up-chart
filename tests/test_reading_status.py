"""Tests for the books being read, paused and begun (tooltip line)."""

import config_helpers as ch
import export_reading_status as ers
import pytest
import status_summary as ss

READING = {"wird gelesen", "reading"}
PAUSED = {"pausiert", "paused"}


def _tr(text):
    return text


class _RaisingDb:
    """db_api whose ``all_field_for`` raises KeyError for given fields,
    as calibre does for a column that does not exist."""

    def __init__(self, inner, missing):
        self.inner, self.missing = inner, set(missing)

    def all_book_ids(self):
        return self.inner.all_book_ids()

    def all_field_for(self, field, ids):
        if field in self.missing:
            raise KeyError(field)
        return self.inner.all_field_for(field, ids)


def _books():
    return {
        1: {"#status": "wird gelesen", "#gelesen": False, "#prog": 40},
        2: {"#status": "Reading", "#gelesen": False, "#prog": 0},
        3: {"#status": "pausiert", "#gelesen": False, "#prog": 77},
        4: {"#status": "SuB", "#gelesen": False, "#prog": 12},     # started
        5: {"#status": "SuB", "#gelesen": False, "#prog": 0},
        6: {"#status": "SuB", "#gelesen": False, "#prog": None},
        7: {"#status": "wird gelesen", "#gelesen": True, "#prog": 100},
        8: {"#status": "SuB", "#gelesen": None, "#prog": "n/a"},
        9: {"#status": None, "#gelesen": False, "#prog": 5},         # started
    }


def test_parse_status_values():
    assert ch.parse_status_values(" Wird gelesen, READING ,, paused") == {
        "wird gelesen", "reading", "paused"}
    assert ch.parse_status_values("") == set()
    assert ch.parse_status_values(None) == set()


def test_default_status_values_cover_german_and_english():
    reading = ch.parse_status_values(ch.DEFAULT_STATUS_READING)
    paused = ch.parse_status_values(ch.DEFAULT_STATUS_PAUSED)
    assert {"wird gelesen", "currently reading"} <= reading
    assert {"pausiert", "paused"} <= paused
    assert ch.DEFAULT_STATUS_COLUMN == "#status"


def test_reading_status_counts(make_db):
    counts = ers.reading_status(make_db(_books()), "#status", READING,
                                PAUSED, "#gelesen", "#prog")
    # read books are left out; 4 and 9 are begun without a matching status
    assert counts == {"reading": 2, "paused": 1, "started": 2}


def test_reading_status_without_progress_column(make_db):
    counts = ers.reading_status(make_db(_books()), "#status", READING,
                                PAUSED, "#gelesen", None)
    assert counts == {"reading": 2, "paused": 1, "started": 0}


def test_reading_status_missing_progress_column_is_ignored(make_db):
    db = _RaisingDb(make_db(_books()), {"#prog"})
    counts = ers.reading_status(db, "#status", READING, PAUSED, "#gelesen",
                                "#prog")
    assert counts == {"reading": 2, "paused": 1, "started": 0}


def test_reading_status_no_or_unknown_status_column(make_db):
    db = make_db(_books())
    assert ers.reading_status(db, "", READING, PAUSED) is None
    assert ers.reading_status(db, None, READING, PAUSED) is None
    missing = _RaisingDb(db, {"#nope"})
    assert ers.reading_status(missing, "#nope", READING, PAUSED) is None


def test_reading_status_column_with_several_values(make_db):
    books = {1: {"#status": ("Backlog", "Reading"), "#read": False},
             2: {"#status": ("Backlog",), "#read": False},
             3: {"#status": (), "#read": False}}
    counts = ers.reading_status(make_db(books), "#status", READING, PAUSED,
                                "#read")
    assert counts == {"reading": 1, "paused": 0, "started": 0}


def test_reading_status_default_read_column(make_db):
    books = {1: {"#status": "reading", "#gelesen": True},
             2: {"#status": "reading", "#gelesen": False}}
    counts = ers.reading_status(make_db(books), "#status", READING, PAUSED)
    assert counts["reading"] == 1


# --- tooltip line ---------------------------------------------------------

@pytest.mark.parametrize("counts, expected", [
    ({"reading": 4, "paused": 4, "started": 6},
     ["In progress: 4 · paused: 4 · started: 6"]),
    ({"reading": 5, "paused": 0, "started": 0}, ["In progress: 5"]),
    ({"reading": 0, "paused": 2, "started": 1}, ["paused: 2 · started: 1"]),
    ({"reading": 0, "paused": 0, "started": 0}, []),
    (None, []),
])
def test_reading_status_lines(counts, expected):
    assert ss.reading_status_lines(counts, _tr) == expected


def test_status_summary_puts_the_line_below_the_tbr_share():
    from datetime import date
    rows = [(date(2026, 11, 3), 10, 2, 8)]
    counts = {"reading": 1, "paused": 0, "started": 0}
    _text, tooltip = ss.status_summary(rows, _tr, reading=counts)
    lines = tooltip.split("\n")
    assert lines[1].startswith("TBR: 8")
    assert lines[2] == "In progress: 1"             # without the monthly goal
    _text, tooltip = ss.status_summary(rows, _tr)
    assert "In progress" not in tooltip
