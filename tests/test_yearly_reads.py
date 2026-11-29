"""Tests for the books read per year."""

from datetime import date, datetime

import export_reading_status as ers

TODAY = date(2026, 11, 29)


def _books():
    return {
        # read with a known date: counted in the year of the last read
        1: {"timestamp": datetime(2020, 1, 5), "#gelesen": True,
            "#last_read": datetime(2021, 3, 1)},
        2: {"timestamp": datetime(2020, 2, 1), "#gelesen": True,
            "#last_read": datetime(2021, 12, 31)},
        # no last read: estimated, in the year added
        3: {"timestamp": datetime(2019, 6, 1), "#gelesen": True,
            "#last_read": None},
        # last read before added: estimated as well
        4: {"timestamp": datetime(2022, 4, 1), "#gelesen": True,
            "#last_read": datetime(2020, 1, 1)},
        # unread, or without a date added: left out
        5: {"timestamp": datetime(2021, 1, 1), "#gelesen": False,
            "#last_read": datetime(2021, 5, 1)},
        6: {"timestamp": None, "#gelesen": True,
            "#last_read": datetime(2021, 5, 1)},
        7: {"timestamp": datetime(2021, 1, 1), "#gelesen": None,
            "#last_read": None},
    }


def test_reads_by_year_splits_known_and_estimated(make_db):
    years = ers.reads_by_year(make_db(_books()), "#gelesen", "#last_read")
    assert years == {
        2021: {"known": [1, 2], "estimated": []},
        2019: {"known": [], "estimated": [3]},
        2022: {"known": [], "estimated": [4]},
    }


def test_reads_by_year_default_columns(make_db):
    books = {1: {"timestamp": datetime(2020, 1, 5), "#gelesen": True,
                 "#last_read": datetime(2020, 3, 1)}}
    assert ers.reads_by_year(make_db(books)) == {
        2020: {"known": [1], "estimated": []}}
    assert ers.reads_by_year(make_db({})) == {}


def _years(**counts):
    return {int(y[1:]): {"known": list(range(n)), "estimated": []}
            for y, n in counts.items()}


def test_yearly_summary_average_of_the_last_five_full_years():
    years = _years(y2019=7, y2020=62, y2021=25, y2022=56, y2023=51,
                   y2024=46, y2025=75, y2026=72)
    summary = ers.yearly_summary(years, TODAY)
    assert summary["average_years"] == 5
    assert summary["average"] == (25 + 56 + 51 + 46 + 75) / 5
    assert (summary["best_year"], summary["best_count"]) == (2025, 75)


def test_yearly_summary_best_year_may_be_the_current_one():
    summary = ers.yearly_summary(_years(y2025=10, y2026=12), TODAY)
    assert (summary["best_year"], summary["best_count"]) == (2026, 12)


def test_yearly_summary_best_year_tie_takes_the_later_year():
    summary = ers.yearly_summary(_years(y2024=9, y2025=9), TODAY)
    assert summary["best_year"] == 2025


def test_yearly_summary_counts_empty_years_but_not_before_the_first():
    # 2023 and 2025 have books; 2024 is a year with none; 2022 and
    # earlier come before the first year and are not averaged
    summary = ers.yearly_summary(_years(y2023=6, y2025=3), TODAY)
    assert summary["average_years"] == 3                # 2023 to 2025
    assert summary["average"] == (6 + 0 + 3) / 3


def test_yearly_summary_without_a_full_year_or_books():
    summary = ers.yearly_summary(_years(y2026=4), TODAY)
    assert summary["average"] is None and summary["average_years"] == 0
    assert (summary["best_year"], summary["best_count"]) == (2026, 4)
    assert ers.yearly_summary({}, TODAY) is None


def test_yearly_summary_default_today():
    assert ers.yearly_summary(_years(y2000=1))["average_years"] == (
        ers.YEARLY_AVERAGE_YEARS)


def test_read_outliers_by_year():
    read = [3, 3, 4, 3, 3, 40, 3, 4, 3, 3, 3, 4, 3, 3]
    rates = [(ers.month_end(2019 + (i // 12), i % 12 + 1), 4, r, 0.0, 0.0)
             for i, r in enumerate([0] + read)]
    assert ers.read_outliers_by_year(rates) == {2019: [(7, 40)]}
    assert ers.read_outliers_by_year([]) == {}
