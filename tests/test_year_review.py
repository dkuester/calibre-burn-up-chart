"""Tests for the year in review (figures and report sections)."""

from datetime import date

import report as rp
import status_summary as ss
import year_review as yr

# (date, total, read, backlog) as export_snapshots() returns them
ROWS = [
    (date(2024, 12, 31), 100, 40, 60),
    (date(2025, 1, 31), 105, 42, 63),
    (date(2025, 2, 28), 108, 50, 58),
    (date(2025, 3, 31), 110, 55, 55),
    (date(2025, 12, 31), 120, 70, 50),
    (date(2026, 1, 31), 125, 72, 53),
    (date(2026, 2, 28), 126, 80, 46),
    (date(2026, 3, 31), 126, 86, 40),
    (date(2026, 4, 30), 130, 87, 43),
    (date(2026, 5, 15), 131, 88, 43),
]
YEARS = {
    2024: {"known": [1, 2, 3], "estimated": []},
    2025: {"known": [4, 5, 6, 7, 8], "estimated": [9]},
    2026: {"known": [10, 11], "estimated": []},
}
PAGES = {4: 300, 5: 200, 6: 100, 7: 400, 9: 50}
TITLES = {7: "Thick one"}
TODAY = date(2026, 5, 15)


def _review(year, today=TODAY, rows=ROWS, years=YEARS, outliers=None,
            titles=TITLES, pages=PAGES):
    return yr.review(rows, years, pages, 250, titles, outliers or {},
                     year, today)


def test_finished_year():
    rv = _review(2025, outliers={2025: [(12, 15)]})
    assert rv["complete"] and rv["through"] == 12
    assert rv["book_ids"] == [4, 5, 6, 7, 8, 9]
    assert (rv["books"], rv["estimated"]) == (6, 1)
    assert rv["previous"] == {"current": 6, "books": 3, "through": None}
    # book 8 has no page count: the median stands in
    assert rv["pages"] == {"total": 1300, "books": 6, "known": 5}
    assert rv["previous_pages"] is None
    assert rv["record"] == (12, 15, True)
    assert rv["streak"] == (2, 2, 3)
    assert rv["backlog"] == {"start": 60, "end": 50, "added": 20,
                             "read": 30, "previous_change": None}
    assert rv["thickest"] == {"title": "Thick one", "pages": 400}


def test_running_year_compares_the_months_that_are_over():
    rv = _review(2026)
    assert not rv["complete"] and rv["through"] == 4
    assert rv["previous"] == {"current": 17, "books": 15, "through": 4}
    assert rv["previous_pages"] is None
    # the month in progress counts for the record
    assert rv["record"] == (2, 8, False)
    assert rv["streak"] == (2, 2, 3)
    assert rv["backlog"] == {"start": 50, "end": 43, "added": 11,
                             "read": 18, "previous_change": -10}


def test_month_end_today_counts_that_month():
    assert _review(2026, today=date(2026, 4, 30))["through"] == 4


def test_january_has_no_month_to_compare():
    rv = _review(2026, today=date(2026, 1, 10))
    assert rv["through"] == 0 and rv["previous"] is None


def test_no_snapshot_before_the_previous_year():
    rv = _review(2025, today=date(2025, 2, 10))
    assert rv["through"] == 1 and rv["previous"] is None


def test_year_without_books():
    rv = _review(2027, today=date(2027, 3, 3), pages={})
    assert rv["books"] == 0 and rv["pages"] is None
    assert rv["record"] is None and rv["thickest"] is None
    assert rv["previous"] == {"current": 0, "books": 10, "through": 2}


def test_future_year_has_nothing_yet():
    rv = _review(2030)
    assert rv["through"] == 0 and rv["record"] is None
    assert rv["previous"] is None


def test_year_before_the_data():
    rv = _review(2020, today=date(2020, 12, 31))
    assert rv["previous"] is None and rv["streak"] is None
    assert rv["backlog"]["start"] is None and rv["backlog"]["end"] is None


def test_missing_previous_year_counts_as_zero():
    years = {2020: {"known": [1], "estimated": []},
             2022: {"known": [2], "estimated": []}}
    rv = _review(2022, today=date(2023, 1, 5), years=years)
    assert rv["previous"] == {"current": 1, "books": 0, "through": None}
    assert rv["previous_pages"] is None


def test_previous_pages_of_a_finished_year():
    rv = _review(2026, today=date(2027, 1, 5), pages={1: 100, 10: 50})
    assert rv["previous_pages"] is None  # 2025 has no page count at all
    rv = _review(2025, pages={1: 100, 4: 50})
    assert rv["previous_pages"] == {"total": 100 + 2 * 250, "books": 3,
                                    "known": 1}


def test_thickest_book_without_title_and_ties():
    rv = _review(2025, titles={}, pages={5: 300, 4: 300})
    assert rv["thickest"] == {"title": "", "pages": 300}


def test_pages_without_median():
    assert yr._pages([1, 2], {1: 100}, None) == {
        "total": 100, "books": 2, "known": 1}


def _rows(backlogs):
    """One snapshot per month of 2025 with these TBR values."""
    return [(ss._months_back(date(2025, month, 1), 0), 10, 0, value)
            for month, value in enumerate(backlogs, start=1)]


def test_longest_streak_wins():
    # falls Feb-Mar (2 months), then Jun-Aug (3 months); Oct is a single
    # month and does not count
    rows = _rows([10, 9, 8, 9, 9, 8, 7, 6, 7, 6, 7, 7])
    assert yr._streak(rows, 2025) == (3, 6, 8)
    assert yr._streak(rows, 2024) is None


def test_a_shorter_later_run_does_not_replace_the_first():
    rows = _rows([10, 9, 8, 7, 8, 7, 6, 7])
    assert yr._streak(rows, 2025) == (3, 2, 4)


def tr(text):
    return text


def _values(section):
    return dict(section["rows"])


def test_sections_of_a_finished_year():
    rv = _review(2025, outliers={2025: [(12, 15)]})
    reading, tbr = rp.year_review_sections(rv, tr, ".")
    assert reading["heading"] == "Year in review 2025"
    values = _values(reading)
    assert values["Books read"] == "6 (1 of them with an estimated year)"
    assert values["Previous year"] == "3 (+3)"
    assert values["Pages read"] == "1,300"
    assert "Pages in the previous year" not in values
    assert values["Best month"] == "Dec 2025: 15 books (bulk import?)"
    assert values["Thickest book"] == "Thick one (400 pages)"
    assert reading["note"] == (
        "5 of 6 books have a page count; the others are estimated with "
        "the median of the library.")
    assert tbr["heading"] == "TBR in 2025"
    tvalues = _values(tbr)
    assert tvalues["TBR"] == "60 → 50 (−10)"
    assert tvalues["Books added"] == "20"
    assert tvalues["Books read"] == "30"
    assert "Change in the previous year" not in tvalues
    assert tvalues["Longest reduction streak"] == "2 months (Feb–Mar)"


def test_sections_of_a_running_year():
    rv = _review(2026)
    reading, tbr = rp.year_review_sections(rv, tr, ",")
    values = _values(reading)
    assert values["Previous year until the end of Apr"] == \
        "15 against 17 this year (+2)"
    assert values["Best month"] == "Feb 2026: 8 books"
    assert "not over yet" in reading["note"]
    assert _values(tbr)["Change in the previous year"] == "−10"


def test_sections_with_previous_pages_and_decimal_comma():
    rv = _review(2025, pages={1: 100, 4: 5000, 5: 5000})
    rv["estimated"] = 2
    reading, _tbr = rp.year_review_sections(rv, tr, ",")
    values = _values(reading)
    assert reading["note"].startswith("33 % of the books have no usable")
    # 2025: 2 known + 4 estimated with 250; 2024: 1 known + 2 estimated
    assert values["Pages read"] == "11.000"
    assert values["Pages in the previous year"] == "600 (+10.400)"


def test_sections_without_figures():
    rv = _review(2020, today=date(2020, 12, 31), pages={})
    reading, *rest = rp.year_review_sections(rv, tr, ".")
    assert rest == []
    assert _values(reading) == {"Books read": "0"}
    assert reading["note"] is None


def test_borrowed_books_count_as_read_but_not_in_the_stock_figures():
    # the stock rows hold 5 books fewer read in 2026 than the whole library
    stock = [(d, t - 3 * (d.year == 2026), r - 3 * (d.year == 2026),
              b) for d, t, r, b in ROWS]
    whole = ROWS
    rv = yr.review(stock, YEARS, PAGES, 250, TITLES, {}, 2026, TODAY,
                   read_rows=whole, loans={2026: [10, 11], 2025: [4]})
    assert rv["loans"] == 2
    # books read and the comparison come from the whole library ...
    assert rv["previous"] == {"current": 17, "books": 15, "through": 4}
    # ... the TBR figures from the stock rows
    assert rv["backlog"] == yr.review(
        stock, YEARS, PAGES, 250, TITLES, {}, 2026, TODAY)["backlog"]
    assert yr.review(ROWS, YEARS, PAGES, 250, TITLES, {}, 2026,
                     TODAY)["loans"] == 0


def test_the_books_line_names_the_borrowed_ones():
    rv = _review(2025, outliers={2025: [(12, 15)]})
    rv["loans"] = 2
    reading, _tbr = rp.year_review_sections(rv, tr, ".")
    assert _values(reading)["Books read"] == (
        "6 (1 of them with an estimated year) (2 of them borrowed)")
