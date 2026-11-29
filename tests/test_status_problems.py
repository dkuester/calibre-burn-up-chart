"""Tests for the books whose status does not fit (data quality)."""

import export_reading_status as ers

READING = {"wird gelesen", "reading"}
PAUSED = {"pausiert", "paused"}


class _RaisingDb:
    def __init__(self, inner, missing):
        self.inner, self.missing = inner, set(missing)

    def all_book_ids(self):
        return self.inner.all_book_ids()

    def all_field_for(self, field, ids):
        if field in self.missing:
            raise KeyError(field)
        return self.inner.all_field_for(field, ids)


def _books():
    def book(title, status, read, progress):
        return {"title": title, "#status": status, "#gelesen": read,
                "#prog": progress}
    return {
        1: book("Read but reading", "wird gelesen", True, 100),
        2: book("Read but paused", "Paused", True, 100),
        3: book("Started", "SuB", False, 12),
        4: book("Reading, no progress", "Reading", False, 0),
        5: book("Reading, unknown progress", "wird gelesen", False, None),
        6: book("Paused, no progress", "pausiert", False, 0),   # fine
        7: book("Reading, fine", "wird gelesen", False, 40),
        8: book("Unread", "SuB", False, 0),
        9: book("Read", "gelesen", True, 100),
        10: book("Begun, no status", None, False, 5),
        11: book("A started one", "SuB", False, "n/a"),          # unusable
    }


def _kinds(problems):
    return [(p["kind"], p["title"]) for p in problems]


def test_status_problems_find_the_three_kinds_in_order(make_db):
    problems = ers.status_problems(make_db(_books()), "#status", READING,
                                   PAUSED, "#gelesen", "#prog")
    assert _kinds(problems) == [
        ("read_but_active", "Read but paused"),
        ("read_but_active", "Read but reading"),
        ("started", "Begun, no status"),
        ("started", "Started"),
        ("no_progress", "Reading, no progress"),
        ("no_progress", "Reading, unknown progress"),
    ]
    first = problems[0]
    assert (first["book_id"], first["status"], first["progress"]) == (
        2, "Paused", 100.0)
    assert problems[-1]["progress"] is None


def test_status_problems_without_a_progress_column_check_only_the_read_books(
        make_db):
    for progress_column in (None, ""):
        problems = ers.status_problems(make_db(_books()), "#status", READING,
                                       PAUSED, "#gelesen", progress_column)
        assert {p["kind"] for p in problems} == {"read_but_active"}
    missing = _RaisingDb(make_db(_books()), {"#prog"})
    problems = ers.status_problems(missing, "#status", READING, PAUSED,
                                   "#gelesen", "#prog")
    assert {p["kind"] for p in problems} == {"read_but_active"}


def test_status_problems_without_a_usable_status_column(make_db):
    db = make_db(_books())
    assert ers.status_problems(db, "", READING, PAUSED) == []
    assert ers.status_problems(db, None, READING, PAUSED) == []
    missing = _RaisingDb(db, {"#nope"})
    assert ers.status_problems(missing, "#nope", READING, PAUSED) == []


def test_status_problems_column_with_several_values_and_default_read_column(
        make_db):
    books = {1: {"title": "Tagged", "#status": ("Backlog", "Reading"),
                 "#gelesen": True},
             2: {"title": None, "#status": ("Backlog",), "#gelesen": True}}
    problems = ers.status_problems(make_db(books), "#status", READING,
                                   PAUSED)
    assert [(p["title"], p["status"]) for p in problems] == [
        ("Tagged", "Backlog, Reading")]


def test_status_csv_rows(make_db):
    problems = ers.status_problems(make_db(_books()), "#status", READING,
                                   PAUSED, "#gelesen", "#prog")
    labels = {k: k.upper() for k in ers.STATUS_KINDS}
    rows = ers.status_csv_rows(problems, labels)
    assert rows[0] == ["READ_BUT_ACTIVE", "Read but paused", "Paused",
                       "100", 2]
    assert rows[-1] == ["NO_PROGRESS", "Reading, unknown progress",
                        "wird gelesen", "", 5]
    assert ers.status_csv_rows([], labels) == []


def test_status_text():
    assert ers._status_text(None) == ""
    assert ers._status_text("SuB") == "SuB"
    assert ers._status_text(("A", None, "B")) == "A, B"
