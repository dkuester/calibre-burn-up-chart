"""Tests for the months that skew the forecast (data_gaps)."""

from datetime import date, datetime

import data_gaps as dg
import export_reading_status as ers
from conftest import FakeDbApi


def _rates(added, read=None, start=(2020, 1)):
    """``compute_rates()``-style rows, one complete month each; the first
    month stands for the initial stock and is skipped."""
    year, month = start
    rows = []
    for i, a in enumerate(added):
        r = read[i] if read is not None else 3
        rows.append((ers.month_end(year, month), a, r, 0.0, 0.0))
        month += 1
        if month > 12:
            year, month = year + 1, 1
    return rows


def _missing(year, month, count, first_id=1):
    return [{"problem": ers.MISSING_LAST_READ, "book_id": first_id + n,
             "added": date(year, month, 5 + n % 20)} for n in range(count)]


# 15 quiet months from 2020-02, then a bulk month in 2021-02 (index 7+...)
QUIET = [3, 5, 4, 3, 6, 4, 80, 5, 4, 3, 6, 4, 5, 3, 4]


def test_a_bulk_month_in_the_window_is_found():
    rates = _rates([0] + QUIET)
    gaps = dg.gap_months(rates)
    assert len(gaps) == 1
    gap = gaps[0]
    assert gap["kind"] == dg.GAP_ADDED
    assert gap["month"] == date(2020, 8, 31)
    assert (gap["added"], gap["read"]) == (80, 3)
    assert gap["usual"] == 4
    assert gap["excess"] == 76
    assert gap["missing"] is None
    assert gap["book_ids"] == []


def test_months_outside_the_window_are_left_out():
    # the bulk month lies more than 24 full months back
    rates = _rates([0] + QUIET + [4] * 30)
    assert ers.outlier_months(rates)["added"]
    assert dg.gap_months(rates) == []


def test_no_months_give_no_gaps():
    assert dg.gap_months([]) == []
    assert dg.gap_months(_rates([5])) == []


def test_ids_and_import_days_are_attached():
    rates = _rates([0] + QUIET)
    days = [{"added": date(2020, 8, 11)}, {"added": date(2020, 9, 2)}]
    gaps = dg.gap_months(rates, import_days=days,
                         by_month={(2020, 8): [7, 8], (2020, 3): [1]})
    assert gaps[0]["import_days"] == 1
    assert gaps[0]["book_ids"] == [7, 8]


def test_many_read_books_without_a_date_are_found():
    rates = _rates([0] + [4] * 12, [0] + [3] * 5 + [14] + [3] * 6)
    problems = _missing(2020, 7, 12)
    gaps = dg.gap_months(rates, problems)
    assert len(gaps) == 1
    gap = gaps[0]
    assert gap["kind"] == dg.GAP_NO_READ_DATE
    assert gap["month"] == date(2020, 7, 31)
    assert (gap["missing"], gap["read"], gap["excess"]) == (12, 14, None)
    assert gap["book_ids"] == [p["book_id"] for p in problems]


def test_few_or_a_small_share_without_a_date_do_not_count():
    # 9 books: below the minimum; 12 of 30 read: below the share;
    # read before added is no missing date
    rates = _rates([0] + [4] * 12, [0] + [3] * 5 + [30] + [3] * 6)
    assert dg.gap_months(rates, _missing(2020, 7, 12)) == []
    rates = _rates([0] + [4] * 12, [0] + [3] * 5 + [14] + [3] * 6)
    assert dg.gap_months(rates, _missing(2020, 7, 9)) == []
    early = [dict(p, problem=ers.READ_BEFORE_ADDED)
             for p in _missing(2020, 7, 12)]
    assert dg.gap_months(rates, early) == []


def test_one_month_can_have_both_kinds():
    added = [3, 5, 4, 3, 6, 4, 80, 5, 4, 3, 6, 4, 5, 3, 4]
    read = [0] + [3] * 6 + [20] + [3] * 8
    rates = _rates([0] + added, read)
    gaps = dg.gap_months(rates, _missing(2020, 8, 15))
    assert [g["kind"] for g in gaps] == [dg.GAP_ADDED, dg.GAP_NO_READ_DATE]
    assert gaps[0]["month"] == gaps[1]["month"]


def test_a_month_with_both_kinds_counts_once():
    assert dg.gap_month_count([]) == 0
    gaps = [{"month": date(2020, 8, 31)}, {"month": date(2020, 8, 31)},
            {"month": date(2020, 9, 30)}]
    assert dg.gap_month_count(gaps) == 2


def test_added_by_month():
    db = FakeDbApi({
        1: {"timestamp": datetime(2024, 3, 2, 10)},
        2: {"timestamp": date(2024, 3, 30)},
        3: {"timestamp": date(2024, 4, 1)},
        4: {},
    })
    assert dg.added_by_month(db) == {(2024, 3): [1, 2], (2024, 4): [3]}


def test_forecast_effect_without_the_bulk_months():
    rates = _rates([0] + QUIET)
    gaps = dg.gap_months(rates)
    effect = dg.forecast_effect(rates, gaps)
    assert effect["slope_without"] < effect["slope"]
    fc = ers.robust_rates(rates, {(2020, 8): 76})
    assert effect["slope_without"] == fc["added"] - fc["read"]


def test_forecast_effect_needs_an_added_month():
    assert dg.forecast_effect(_rates([0] + QUIET), []) is None
    rates = _rates([0] + [4] * 12, [0] + [3] * 5 + [14] + [3] * 6)
    gaps = dg.gap_months(rates, _missing(2020, 7, 12))
    assert dg.forecast_effect(rates, gaps) is None


def test_csv_rows():
    rates = _rates([0] + QUIET)
    gaps = dg.gap_months(rates, by_month={(2020, 8): [7, 8]})
    rows = dg.gap_csv_rows(gaps, "%d.%m.%Y", {dg.GAP_ADDED: "Added"})
    assert rows == [["31.08.2020", "Added", 80, 3, 4.0, "", 0, "7 8"]]
    gaps = dg.gap_months(
        _rates([0] + [4] * 12, [0] + [3] * 5 + [14] + [3] * 6),
        _missing(2020, 7, 12))
    row = dg.gap_csv_rows(gaps, "%d.%m.%Y", {dg.GAP_NO_READ_DATE: "X"})[0]
    assert row[5] == 12
