"""Tests for the forecast back-test tool (tools/backtest_forecast.py)."""

import csv
import random
from datetime import date

import backtest_forecast as bt
import export_reading_status as ers
import pytest


def _snapshots(years=8, seed=1):
    """Monthly cumulative ``(date, total, read, backlog)`` snapshots of a
    library that buys about 6 and reads about 4 books a month."""
    rng = random.Random(seed)
    rows, total, read = [], 0, 0
    for i in range(years * 12):
        total += rng.randint(3, 9)
        read += rng.randint(2, 6)
        year, month = 2018 + i // 12, i % 12 + 1
        rows.append((ers.month_end(year, month), total, read, total - read))
    return rows


def _write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "total", "read", "backlog"])
        for r in rows:
            w.writerow([r[0].isoformat(), r[1], r[2], r[3]])


def test_load_snapshots_round_trip(tmp_path):
    rows = _snapshots(1)
    path = tmp_path / "s.csv"
    _write(path, reversed(rows))                  # order does not matter
    assert bt.load_snapshots(path) == rows


def test_backtest_structure_and_sensible_numbers():
    result = bt.backtest(_snapshots(), years=5)
    assert result["forecasts"] == 61
    current = result["methods"][bt.CURRENT]
    assert [current[h]["n"] for h in bt.HORIZONS] == [58, 55, 49]
    assert set(result["methods"]) == set(bt.METHODS)
    # a steadily growing TBR: "no change" is far worse than the current one
    for h in bt.HORIZONS:
        assert (result["methods"]["no change"][h]["mae"]
                > current[h]["mae"])
    assert all(0 <= inside <= total
               for inside, total in result["coverage"].values())
    assert result["k"] > 0
    assert all(k > 0 for k in result["k_halves"])
    assert set(result["halves"]) == set(bt.METHODS)


def test_backtest_without_enough_history():
    rows = _snapshots(1)[:2]
    result = bt.backtest(rows, years=5)
    assert result["forecasts"] == 0
    assert result["k"] is None and result["k_halves"] == (None, None)
    assert result["methods"][bt.CURRENT][12] == {
        "n": 0, "mae": None, "bias": None}
    text = bt.format_report(result)
    assert "0 of 0" in text and "suggest -" in text


def test_last_full_month_depends_on_today():
    assert bt._last_full_month(date(2025, 6, 15)) == date(2025, 5, 31)
    assert bt._last_full_month(date(2025, 6, 30)) == date(2025, 6, 30)
    assert bt._last_full_month(date(2025, 1, 3)) == date(2024, 12, 31)


def test_backtest_window_moves_with_today():
    rows = _snapshots()
    early = bt.backtest(rows, years=2, today=date(2025, 6, 15))
    late = bt.backtest(rows, years=2, today=date(2025, 6, 30))
    assert early["forecasts"] == late["forecasts"] == 25
    assert early["methods"] != late["methods"]


def test_format_report_lists_every_method_and_the_calibration():
    text = bt.format_report(bt.backtest(_snapshots()))
    for name in bt.METHODS:
        assert name in text
    assert "months ahead (n = 58)" in text
    assert "BAND_CALIBRATION is %s" % ers.BAND_CALIBRATION in text


def test_main_prints_the_report(tmp_path, capsys):
    path = tmp_path / "s.csv"
    _write(path, _snapshots())
    assert bt.main([str(path), "--years", "3"]) == 0
    assert "Forecast back-test:" in capsys.readouterr().out


def test_main_rejects_an_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    _write(path, [])
    with pytest.raises(SystemExit) as stop:
        bt.main([str(path)])
    assert stop.value.code == 2


def test_capped_mean_caps_instead_of_dropping():
    values = [1, 2, 3, 4, 100]
    # the 100 is capped at 4, the 1 raised to 2: (2 + 2 + 3 + 4 + 4) / 5
    assert bt._wins_mean(values, 0.2) == 3.0
    assert bt._wins_mean([5, 7], 0.2) == 6.0       # too few to cap


def test_weighted_mean_favours_the_newest_values():
    assert bt._weighted_mean([0, 0, 0, 10], 1) > 5
    assert bt._weighted_mean([4, 4, 4], 6) == 4


def test_quantile_interpolates():
    assert bt._quantile([1, 2, 3, 4], 0.5) == 2.5
    assert bt._quantile([7], 0.8) == 7
