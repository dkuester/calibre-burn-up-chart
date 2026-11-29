"""Tests for the outlier months of the purchase-rate chart."""

import export_reading_status as ers


def _rates(added, read=None, start=(2020, 1)):
    """``compute_rates()``-style rows, one complete month each; the first
    month stands for the initial stock and is never an outlier."""
    year, month = start
    rows = []
    for i, a in enumerate(added):
        r = read[i] if read is not None else 3
        rows.append((ers.month_end(year, month), a, r, 0.0, 0.0))
        month += 1
        if month > 12:
            year, month = year + 1, 1
    return rows


def test_a_bulk_month_is_an_outlier():
    added = [3, 5, 4, 3, 6, 4, 80, 5, 4, 3, 6, 4, 5, 3, 4]
    rates = _rates([0] + added)
    found = ers.outlier_months(rates)
    assert found["added"] == {rates[7][0]}              # the 80
    assert found["read"] == set()


def test_a_few_books_above_a_quiet_median_do_not_count():
    # 12 and 22 against a median of 3: far in relative terms, but less
    # than 20 books above it
    for spike in (12, 22):
        added = [3, 3, 3, 3, 3, spike, 3, 3, 3, 3, 3, 3]
        assert ers.outlier_months(_rates([0] + added))["added"] == set()
    added = [3, 3, 3, 3, 3, 23, 3, 3, 3, 3, 3, 3]
    assert len(ers.outlier_months(_rates([0] + added))["added"]) == 1


def test_a_strong_reading_month_is_not_an_outlier():
    read = [3, 4, 3, 3, 4, 16, 3, 4, 3, 3, 4, 3]
    rates = _rates([4] * 13, [0] + read)
    assert ers.outlier_months(rates)["read"] == set()


def test_reads_are_judged_on_their_own():
    added = [4] * 14
    read = [3, 3, 4, 3, 3, 40, 3, 4, 3, 3, 3, 4, 3, 3]
    rates = _rates([0] + added, [0] + read)
    found = ers.outlier_months(rates)
    assert found["read"] == {rates[6][0]}
    assert found["added"] == set()


def test_a_level_shift_is_not_an_outlier():
    # the purchase level rises for good: the local median follows it
    added = [3] * 30 + [40] * 30
    assert ers.outlier_months(_rates([0] + added))["added"] == set()


def test_noisy_but_ordinary_months_are_not_outliers():
    added = [8, 20, 5, 30, 12, 25, 9, 18, 6, 28, 14, 22, 10, 26]
    assert ers.outlier_months(_rates([0] + added))["added"] == set()


def test_too_few_months_and_the_unfinished_month_are_left_out():
    assert ers.outlier_months(_rates([0, 3, 3, 90, 3])) == {
        "added": set(), "read": set()}
    rates = _rates([0] + [3, 4, 3, 5, 4, 3, 4, 3, 5])
    day = rates[-1][0].replace(day=15)                   # month not over
    rates.append((day.replace(month=day.month + 1), 90, 3, 0.0, 0.0))
    assert ers.outlier_months(rates)["added"] == set()


def test_the_first_month_is_never_an_outlier():
    added = [500, 3, 4, 3, 5, 4, 3, 4, 3, 5, 4, 3]
    assert ers.outlier_months(_rates(added))["added"] == set()
