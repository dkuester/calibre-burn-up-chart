"""Tests for the review of the forecast (forecast_review.py)."""

import random
from datetime import date

import export_reading_status as ers
import forecast_review as fr
import pytest

TODAY = date(2026, 11, 15)


def _snapshots(months=96, seed=1, end=(2026, 10)):
    """Monthly cumulative ``(date, total, read, backlog)`` snapshots up to
    ``end`` of a library that buys about 6 and reads about 4 a month."""
    rng = random.Random(seed)
    rows, total, read = [], 0, 0
    index = end[0] * 12 + end[1] - 1 - (months - 1)
    for i in range(months):
        total += rng.randint(3, 9)
        read += rng.randint(2, 6)
        year, month = divmod(index + i, 12)
        rows.append((ers.month_end(year, month + 1), total, read,
                     total - read))
    return rows


def _fc(rows):
    return ers.forecast_backlog(rows)


def test_month_key_and_origin():
    assert fr.month_key(date(2026, 3, 9)) == "2026-03"
    assert fr._origin("2026-02") == date(2026, 2, 28)


def test_last_full_month():
    assert fr._last_full_month(date(2026, 11, 15)) == date(2026, 10, 31)
    assert fr._last_full_month(date(2026, 11, 30)) == date(2026, 11, 30)


def test_backlog_at_takes_the_latest_snapshot_up_to_the_day():
    rows = _snapshots(12)
    assert fr._backlog_at(rows, rows[5][0]) == rows[5][3]
    assert fr._backlog_at(rows, rows[5][0].replace(day=1)) == rows[4][3]
    assert fr._backlog_at(rows, date(1990, 1, 1)) is None


def test_forecast_entry_holds_low_mid_high_per_horizon():
    rows = _snapshots(30)
    entry = fr.forecast_entry(_fc(rows), fr.SOURCE_RECORDED)
    assert entry["source"] == "recorded"
    assert set(entry["bands"]) == {"3", "6", "12"}
    low, mid, high = entry["bands"]["6"]
    assert low < mid < high
    assert [round(v, 1) for v in ers.forecast_at(_fc(rows), 6)] \
        == [low, mid, high]


def test_forecast_entry_without_forecast_is_none():
    assert fr.forecast_entry(_fc(_snapshots(2)), "recorded") is None


def test_record_forecast_once_per_month():
    fc = _fc(_snapshots(30))
    log = fr.record_forecast({}, fc, date(2026, 11, 3))
    assert list(log) == ["2026-11"]
    again = fr.record_forecast(log, _fc(_snapshots(40)), date(2026, 11, 20))
    assert again == log
    assert fr.record_forecast(log, fc, date(2026, 12, 1)).keys() \
        == {"2026-11", "2026-12"}


def test_record_forecast_without_forecast_changes_nothing():
    assert fr.record_forecast({}, _fc(_snapshots(2)), TODAY) == {}


def test_record_forecast_does_not_change_the_old_log():
    log = {"2026-10": {"source": "recorded", "bands": {}}}
    fr.record_forecast(log, _fc(_snapshots(30)), TODAY)
    assert list(log) == ["2026-10"]


def test_record_forecast_keeps_only_the_newest_months():
    fc = _fc(_snapshots(30))
    log = {}
    for i in range(fr.MAX_RECORDED + 5):
        year, month = divmod(2010 * 12 + i, 12)
        log = fr.record_forecast(log, fc, date(year, month + 1, 1))
    assert len(log) == fr.MAX_RECORDED
    assert "2010-01" not in log
    assert max(log) == "2020-05"


def test_history_entries_cover_the_last_years_with_enough_data():
    rows = _snapshots(96)
    entries = fr.history_entries(rows, TODAY, years=2)
    assert min(entries) == "2024-10"
    assert max(entries) == "2026-10"
    assert len(entries) == 25
    assert {e["source"] for e in entries.values()} == {"history"}


def test_history_entries_skip_months_with_too_little_data():
    rows = _snapshots(5)          # May to Oct 2026 - few months
    entries = fr.history_entries(rows, TODAY)
    assert min(entries) >= "2026-08"
    assert fr.history_entries([], TODAY) == {}


def test_history_entries_skip_origins_before_the_first_snapshot():
    rows = _snapshots(30)
    entries = fr.history_entries(rows, TODAY, years=5)
    assert min(entries) > "2024-04"


def test_history_entry_equals_the_forecast_made_then():
    rows = _snapshots(60)
    entries = fr.history_entries(rows, TODAY, years=1)
    origin = date(2026, 4, 30)
    sub = [r for r in rows if r[0] <= origin]
    assert entries["2026-04"] == fr.forecast_entry(_fc(sub), "history")


def test_merge_entries_prefers_recorded():
    merged = fr.merge_entries({"a": 1, "b": 2}, {"b": 3, "c": 4})
    assert merged == {"a": 1, "b": 3, "c": 4}


def test_evaluate_compares_with_the_tbr_that_followed():
    rows = _snapshots(60)
    entry = {"source": "history",
             "bands": {"3": [10.0, 20.0, 30.0], "6": [0.0, 1.0, 2.0],
                       "12": [0.0, 1.0, 2.0]}}
    results = fr.evaluate({"2026-04": entry}, rows, TODAY)
    # 3 and 6 months after April 2026 are before the last full month
    assert [(r["horizon"], r["target"]) for r in results] \
        == [(3, date(2026, 7, 31)), (6, date(2026, 10, 31))]
    first = results[0]
    assert first["actual"] == fr._backlog_at(rows, date(2026, 7, 31))
    assert first["error"] == 20.0 - first["actual"]
    assert first["key"] == "2026-04" and first["source"] == "history"


def test_evaluate_verdicts():
    rows = _snapshots(60)
    actual = fr._backlog_at(rows, date(2026, 7, 31))

    def verdict(low, high):
        entry = {"source": "history", "bands": {
            "3": [low, 0.0, high], "6": [0.0, 0.0, 0.0],
            "12": [0.0, 0.0, 0.0]}}
        return fr.evaluate({"2026-04": entry}, rows, TODAY)[0]["verdict"]

    assert verdict(actual - 1, actual + 1) == fr.INSIDE
    assert verdict(actual + 1, actual + 5) == fr.BELOW
    assert verdict(actual - 5, actual - 1) == fr.ABOVE
    assert verdict(actual, actual) == fr.INSIDE


def test_evaluate_skips_targets_without_a_snapshot_before():
    rows = _snapshots(60)
    entry = {"source": "history", "bands": {
        "3": [0.0, 0.0, 0.0], "6": [0.0, 0.0, 0.0], "12": [0.0, 0.0, 0.0]}}
    assert fr.evaluate({"1990-01": entry}, rows, TODAY) == []


def test_evaluate_orders_newest_first():
    rows = _snapshots(60)
    entries = fr.history_entries(rows, TODAY, years=1)
    results = fr.evaluate(entries, rows, TODAY)
    keys = [r["key"] for r in results]
    assert keys == sorted(keys, reverse=True)


def _result(horizon, verdict, error=1.0, source="history"):
    return {"horizon": horizon, "verdict": verdict, "error": error,
            "source": source}


def test_summarize():
    results = [_result(3, fr.INSIDE, 2.0), _result(3, fr.BELOW, -4.0),
               _result(6, fr.INSIDE, 3.0, "recorded"),
               _result(6, fr.ABOVE, 3.0)]
    summary = fr.summarize(results)
    assert summary["total"] == 4 and summary["inside"] == 2
    assert summary["share"] == 0.5
    assert summary["recorded"] == 1
    assert summary["by_horizon"] == {3: (1, 2), 6: (1, 2), 12: (0, 0)}
    assert summary["error"] == {3: 3.0, 6: 3.0, 12: None}


def test_summarize_nothing():
    summary = fr.summarize([])
    assert summary["share"] is None and summary["total"] == 0


def _summary(inside, total):
    return fr.summarize([_result(3, fr.INSIDE if i < inside else fr.ABOVE)
                         for i in range(total)])


@pytest.mark.parametrize("inside, total, expected", [
    (5, 10, None),                       # too few to judge
    (13, 20, fr.BAND_NARROW),            # 65 %
    (14, 20, None),                      # 70 %
    (16, 20, None),                      # 80 %
    (19, 20, None),                      # 95 %
    (20, 20, fr.BAND_WIDE),              # 100 %
])
def test_band_verdict(inside, total, expected):
    assert fr.band_verdict(_summary(inside, total)) == expected


def test_review_ties_it_together():
    rows = _snapshots(96)
    recorded = {"2026-04": {"source": "recorded", "bands": {
        "3": [0.0, 0.0, 0.0], "6": [0.0, 0.0, 0.0], "12": [0.0, 0.0, 0.0]}}}
    results, summary, verdict = fr.review(rows, recorded, TODAY)
    assert summary["total"] == len(results) > fr.MIN_COMPARED
    assert summary["recorded"] == 2           # 3 and 6 months of April
    assert verdict in (None, fr.BAND_NARROW, fr.BAND_WIDE)


def test_review_without_data():
    assert fr.review([], {}, TODAY)[1]["total"] == 0
