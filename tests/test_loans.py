"""Tests for the borrowed books (Kindle Unlimited, library, …)."""

from datetime import datetime

import loans as ln

D = datetime


def _book(read=False, added=D(2024, 3, 1), last=None, loan=None,
          source=None, formats=("EPUB",)):
    return {"timestamp": added, "#gelesen": read, "#last_read": last,
            "#abo": loan, "#quelle": source, "formats": formats}


def _db(make_db):
    return make_db({
        1: _book(read=True, last=D(2024, 3, 10)),                 # own book
        2: _book(read=True, last=D(2024, 3, 1), loan=True,        # flag
                 formats=()),
        3: _book(read=True, last=D(2024, 5, 2), source="  KINDLE  unlimited"),
        4: _book(read=True, last=D(2025, 6, 2), source="KU"),     # alias
        5: _book(source="Skoobe"),                                # unread loan
        6: _book(read=True, last=D(2024, 7, 1), source=("Onleihe", "x")),
        7: _book(read=True, last=D(2024, 7, 1), loan=False, source="Kauf"),
    })


def test_parse_values():
    assert ln.parse_values("A, B;C\n\n D ,") == ["A", "B", "C", "D"]
    assert ln.parse_values(None) == []


def test_parse_aliases():
    text = "KU = Kindle Unlimited; Kindle Unl. = Kindle Unlimited\nbad\n= x"
    assert ln.parse_aliases(text) == {
        "KU": "Kindle Unlimited", "Kindle Unl.": "Kindle Unlimited"}
    assert ln.parse_aliases(None) == {}


def test_source_values_follow_the_alias_to_a_wanted_value():
    wanted = ln.source_values(
        ["Kindle Unlimited"],
        {"KU": "kindle  unlimited", "Other": "Not wanted"})
    assert wanted == {"kindle unlimited", "ku"}


def test_loan_ids_by_flag_or_source(make_db):
    db = _db(make_db)
    values = ["Kindle Unlimited", "Skoobe", "Onleihe"]
    aliases = {"KU": "Kindle Unlimited"}
    assert ln.loan_ids(db, "#abo", "#quelle", values, aliases) == {
        2, 3, 4, 5, 6}


def test_loan_ids_with_half_a_setup(make_db):
    db = _db(make_db)
    assert ln.loan_ids(db) == set()
    assert ln.loan_ids(db, flag_column="#abo") == {2}
    assert ln.loan_ids(db, source_column="#quelle") == set()   # no values
    assert ln.loan_ids(db, "", "#quelle", ["Skoobe"]) == {5}


def test_stock_view_hides_the_loans_from_the_calculation(make_db):
    db = _db(make_db)
    view = ln.stock_view(db, True, "#abo")
    assert isinstance(view, ln.StockView)
    assert view.all_book_ids() == {1, 3, 4, 5, 6, 7}
    assert view.all_field_for("#abo", [2]) == {2: True}
    assert ln.full_library(view) is db
    assert view.books is db.books                        # forwarded
    assert ln.hidden_ids(view) == {2}


def test_stock_view_off_or_without_loans_is_the_db_itself(make_db):
    db = _db(make_db)
    assert ln.stock_view(db, False, "#abo") is db
    assert ln.stock_view(db, True, "") is db
    assert ln.full_library(db) is db
    assert ln.hidden_ids(db) == frozenset()


def test_the_backlog_stays_right_without_the_loans(make_db):
    import export_reading_status as ers
    db = _db(make_db)
    today = D(2025, 12, 31).date()
    own = ers.export_snapshots(db, "#gelesen", "#last_read", today=today)
    view = ln.stock_view(db, True, "#abo", "#quelle",
                         ["Kindle Unlimited", "Skoobe", "Onleihe"],
                         {"KU": "Kindle Unlimited"})
    stock = ers.export_snapshots(view, "#gelesen", "#last_read",
                                 today=today)
    assert (own["total"], own["read"]) == (7, 6)
    assert (stock["total"], stock["read"], stock["backlog"]) == (2, 2, 0)
    # the unread loan (book 5) was in the old backlog, now it is not
    assert own["backlog"] == 1


def test_loans_by_year(make_db):
    db = _db(make_db)
    view = ln.stock_view(db, True, "#abo", "#quelle",
                         ["Kindle Unlimited", "Onleihe"],
                         {"KU": "Kindle Unlimited"})
    assert ln.loans_by_year(view, "#gelesen", "#last_read") == {
        2024: [2, 3, 6], 2025: [4]}
    assert ln.loans_by_year(db) == {}


def test_source_counts(make_db):
    db = make_db({
        1: _book(source="B"), 2: _book(source="A"), 3: _book(source="B"),
        4: _book(source=None), 5: _book(source=("ku", "")),
        6: _book(source="Kindle Unlimited")})
    assert ln.source_counts(db, "#quelle", ["Kindle Unlimited"],
                           {"KU": "Kindle Unlimited"}) == [
        ("B", [1, 3], False), ("A", [2], False), ("Kindle Unlimited", [6],
                                                   True),
        ("ku", [5], True)]
    assert ln.source_counts(db, "#quelle")[0] == ("B", [1, 3], False)


def test_candidates_are_read_placeholders_without_a_file(make_db):
    db = make_db({
        1: _book(read=True, added=D(2024, 3, 5), last=D(2024, 3, 5),
                 formats=()),                              # same day
        2: _book(read=True, added=D(2024, 1, 1), last=D(2024, 1, 2),
                 formats=()),                              # next day
        3: _book(read=True, added=D(2024, 3, 5), last=D(2024, 3, 5)),
        4: _book(read=True, added=D(2024, 3, 1), last=D(2024, 3, 9),
                 formats=()),                              # 8 days later
        5: _book(read=True, added=D(2024, 3, 5), last=D(2024, 3, 4),
                 formats=()),                              # before adding
        6: _book(read=False, added=D(2024, 3, 5), last=D(2024, 3, 5),
                 formats=()),                              # unread
        7: _book(read=True, added=D(2024, 3, 5), last=None, formats=()),
        8: _book(read=True, added=None, last=D(2024, 3, 5), formats=()),
        9: _book(read=True, added=D(2024, 4, 1), last=D(2024, 4, 1),
                 formats=(), loan=True),                   # already marked
    })
    assert ln.candidates(db, "#gelesen", "#last_read", exclude={9}) == [
        2, 1]
    assert 9 in ln.candidates(db, "#gelesen", "#last_read")


def test_candidates_use_the_default_columns(make_db):
    db = make_db({1: {"timestamp": D(2024, 3, 5), "#gelesen": True,
                      "#last_read": D(2024, 3, 5), "formats": ()}})
    assert ln.candidates(db) == [1]


def test_the_report_speed_counts_the_borrowed_books_too(make_db):
    import export_reading_status as ers

    def book(read_day, loan=None):
        return {"timestamp": D(2024, 1, 1), "#gelesen": True,
                "#last_read": read_day, "pages": 300, "#abo": loan,
                "formats": ("EPUB",)}

    db = make_db({1: book(D(2024, 2, 10)), 2: book(D(2024, 5, 15), True),
                  3: {"timestamp": D(2024, 1, 1), "#gelesen": False,
                      "pages": 200, "formats": ("EPUB",)}})
    today = D(2024, 6, 15).date()
    view = ln.stock_view(db, True, "#abo")
    data = ers.collect_report_data(view, "#gelesen", "#last_read",
                                   D(2030, 1, 1).date(), 0.5, today=today,
                                   pages_column="pages")
    whole = ers.reading_speed(db, "#gelesen", "#last_read", "pages",
                              today=today)
    stock = ers.reading_speed(view, "#gelesen", "#last_read", "pages",
                              today=today)
    assert data["speed"] == whole
    assert whole["pages_per_month"] is not None
    assert stock["pages_per_month"] is None     # one read month: no speed
